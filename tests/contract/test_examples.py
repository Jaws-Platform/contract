"""Check the public fixtures. Runtime authorization belongs to each executor."""

import json
import re
from copy import deepcopy
from pathlib import Path
import unittest

import hcl2
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
REGISTRIES = {
    "accounts": ("account",), "organizations": ("organization",), "identities": ("managed_group", "approver"),
    "contacts": ("primary_contact", "alternate_contact"),
    "pipelines": ("pipeline",), "profiles": ("profile",),
    "sites": ("site",), "infrastructure": ("infrastructure",), "projects": ("project",),
    "applications": ("application",), "environments": ("environment",),
    # Read historical examples as authored before validating against their tagged schemas.
    "onboarding": ("onboarding",), "resource_types": ("resource_type",),
}


def order_blocks(fields, location):
    """Normalize a service pipeline: one build object, and stages listed in written order."""
    if "build" in fields:
        if len(fields["build"]) != 1:
            raise ValueError(f"{location}: duplicate build")
        (fields["build"],) = fields["build"]
    if "stage" in fields:
        stages = []
        for block in fields["stage"]:
            ((name, steps),) = block.items()
            if any(stage["name"] == name for stage in stages):
                raise ValueError(f"{location}: duplicate stage {name}")
            stages.append({"name": name, **steps})
        fields["stage"] = stages


def normalize_blocks(document, block_types, location):
    """Convert supported labeled HCL blocks to schema maps, preserving their parent scope."""
    children = {"organization": ("access", "ou"), "ou": ("access", "ou"), "account": ("access",)}
    for kind in document.keys() & set(block_types):
        entries = {}
        for block in document[kind]:
            ((label, fields),) = block.items()
            if label in entries:
                raise ValueError(f"{location}: duplicate {kind} {label}")
            if kind in ("pipeline", "deployment"):
                order_blocks(fields, f"{location}/{kind}/{label}")
            if kind in children:
                normalize_blocks(fields, children[kind], f"{location}/{kind}/{label}")
            entries[label] = fields
        document[kind] = entries
    return document


# The fixtures are validated as plain values, using the same shape as HCL2 v7.
HCL_VALUE_OPTIONS = hcl2.SerializationOptions(
    strip_string_quotes=True,
    explicit_blocks=False,
    with_comments=False,
    preserve_heredocs=False,
)


class Traversal(str):
    """Keep unquoted expressions distinct from interpolated strings."""


def typed_values(value):
    if isinstance(value, dict):
        return {typed_values(key): typed_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [typed_values(item) for item in value]
    if isinstance(value, str):
        if value.startswith('"'):
            return json.loads(value)
        if value.startswith("${"):
            return Traversal(value)
    return value


def read_fixture(path, block_types, typed=False):
    with path.open(encoding="utf-8") as source:
        if typed:
            opts = hcl2.SerializationOptions(explicit_blocks=False, with_comments=False)
            raw = hcl2.load(source, serialization_options=opts)
            return normalize_blocks(typed_values(raw), block_types, path)
        return normalize_blocks(hcl2.load(source, serialization_options=HCL_VALUE_OPTIONS), block_types, path)


def read_platform(folder):
    kinds = [kind for kinds in REGISTRIES.values() for kind in kinds]
    platform = read_fixture(folder / "platform.hcl", kinds)
    typed = platform.get("contract_version") in {"0.19.0", "0.20.0", "0.22.0"}
    if typed:
        platform = read_fixture(folder / "platform.hcl", kinds, typed=True)
    if platform.keys() & {"primary_contact", "alternate_contact"}:
        raise ValueError("Named contacts must be declared in registries/contacts.hcl")
    for name in platform["registries"]:
        kinds = REGISTRIES[name]
        fragment = read_fixture(folder / "registries" / f"{name}.hcl", kinds, typed=typed)
        if not fragment or fragment.keys() - set(kinds) or fragment.keys() & platform.keys():
            raise ValueError(f"Expected only {', '.join(kinds)} blocks in {name}.hcl, from one source")
        platform.update(fragment)
    return platform


def validator(kind, root=ROOT, version="v0.15.0"):
    schema = json.loads((root / "schema" / (version if root == ROOT else "") / f"{kind}.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def conflicting_stage_bindings(platform):
    """Describe the physical accounts used for multiple stages in an example."""
    assignments = {}
    bindings = {**platform.get("project", platform.get("onboarding", {}))}
    for name, app in platform.get("application", {}).items():
        bindings[f"application/{name}"] = app
    for project, enrollment in bindings.items():
        for stage, alias in enrollment.get("environments", {}).items():
            account_id = platform["account"][alias]["aws_account_id"]
            assignments.setdefault(account_id, set()).add((project, stage, alias))
    return {account_id: bindings for account_id, bindings in assignments.items()
            if len({stage for _, stage, _ in bindings}) > 1}


def account_environment_mismatches(platform):
    """Map each environment binding to its account's declared label where the two differ."""
    bindings = {f"project/{name}": entry
                for name, entry in platform.get("project", platform.get("onboarding", {})).items()}
    for name, app in platform.get("application", {}).items():
        bindings[f"application/{name}"] = app
    accounts = platform.get("account", {})
    return {(binding, stage): (alias, accounts[alias].get("environment"))
            for binding, enrollment in bindings.items()
            for stage, alias in enrollment.get("environments", {}).items()
            if alias in accounts and accounts[alias].get("environment") != stage}


def project_environments(platform, entry):
    if "application" not in entry:
        return entry.get("environments", {})
    name = entry["application"]
    app = platform.get("application", {}).get(name)
    if app is None:
        raise ValueError(f"unknown application {name}")
    for target in entry["targets"]:
        if target not in app["environments"]:
            raise ValueError(f"unknown target {target}")
    return {target: app["environments"][target] for target in entry["targets"]}


def check_grant_references(platform, enrollment):
    """Check the grant references that normalized JSON Schema cannot resolve."""
    environments = project_environments(platform, enrollment)
    for kind, grant in enrollment.get("infrastructure_grants", {}).items():
        for label in grant["infrastructure"]:
            offering = platform.get("infrastructure", {}).get(label)
            if not offering or offering["kind"] != kind:
                raise ValueError(f"infrastructure: {label} must be a registered {kind} offering")
        for env in grant["environments"]:
            account = environments.get(env)
            if account not in platform.get("account", {}):
                raise ValueError(f"environments: {env} must map to a registered account")
        for env in grant.get("approval_required_in", []):
            if env not in grant["environments"]:
                raise ValueError(f"approval_required_in: {env} must be a granted environment")


def check_operation_grants(platform):
    """Check workload kinds and resolved service routes across the example platform."""
    deployment_kinds = {"site-publish", "private-site", "container-service", "databricks-workspace"}
    target_authority = {}
    for entry in platform["project"].values():
        if entry.get("jobs", {}).keys() & entry.get("deployments", {}).keys():
            raise ValueError("operation name used for both a job and a deployment")
        for kind in ("jobs", "deployments"):
            for grant in entry.get(kind, {}).values():
                pipeline = grant["pipeline"]
                if pipeline not in platform["pipeline"]:
                    raise ValueError("unknown pipeline")
                pipe = platform["pipeline"][pipeline]
                if (kind == "deployments") != (pipe["workload"] in deployment_kinds):
                    raise ValueError("pipeline has wrong operation kind")
                if (pipe["workload"] == "container-service") != ("service" in grant):
                    raise ValueError("service must appear on container deployments only")
                if "service" in grant:
                    route = []
                    for stage in pipe["stages"]:
                        target = stage["target"]
                        alias = project_environments(platform, entry)[target]
                        route.append((target, platform["account"][alias]["aws_account_id"]))
                    for _, account_id in route:
                        key = (account_id, grant["service"])
                        if target_authority.setdefault(key, (pipeline, route)) != (pipeline, route):
                            raise ValueError("conflicting service routes")


def resource_denial(platform, enrollment, name, resource):
    """Return the static grant field denying a new request, before live apply checks."""
    offering = platform.get("infrastructure", {}).get(resource["uses"])
    if offering is None:
        return "uses"
    grant = enrollment.get("infrastructure_grants", {}).get(offering["kind"])
    if grant is None:
        return "infrastructure_grants"
    if resource["uses"] not in grant["infrastructure"]:
        return "infrastructure"
    if resource["environment"] not in grant["environments"]:
        return "environments"
    if "allowed_names" in grant and name not in grant["allowed_names"]:
        return "allowed_names"
    if grant["max_per_project"] == 0:
        return "max_per_project"
    return None


def resolve_operation(platform, project, kind, name):
    """Resolve the example operation exactly as its owner bound it."""
    enrollment = platform["project"][project["project"]]
    grant = enrollment.get(kind + "s", {}).get(name)
    if grant is None:
        raise ValueError("no grant for this operation kind and name")
    inputs = project[kind][name].get("inputs", {})
    pipeline = platform["pipeline"][grant["pipeline"]]
    if set(inputs) != set(pipeline["project_inputs"]):
        raise ValueError("inputs must match the delegated names")
    return grant


class PublicExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platform = read_platform(EXAMPLES / "platform")
        cls.platform_schema = validator("platform")
        cls.project_schema = validator("project")

    def test_platform_and_registry_references(self):
        hub = self.platform
        self.platform_schema.validate(hub)
        self.assertIn(hub["tooling_account"], hub["account"])
        self.assertEqual(conflicting_stage_bindings(hub), {})
        self.assertEqual(account_environment_mismatches(hub), {})
        check_operation_grants(hub)
        for registration in hub["project"].values():
            if "site" in registration:
                self.assertIn(registration["site"], hub["site"])
            accounts = registration.get("environments", {}).values()
            self.assertLessEqual(set(accounts), hub["account"].keys())
            check_grant_references(hub, registration)
        for pipeline in hub["pipeline"].values():
            self.assertLessEqual(set(pipeline.get("allowed_profiles", [])), hub["profile"].keys())

    def test_service_route_order(self):
        pipe = self.platform["pipeline"]["api-release"]
        for targets, allowed in [
            (["prod"], True), (["dev"], True), (["dev", "prod"], True),
            (["stage", "prod"], True), (["dev", "stage", "prod"], True),
            ([], False), (["stage"], False), (["dev", "stage"], False),
            (["dev", "dev", "prod"], False), (["prod", "dev"], False),
            (["stage", "dev", "prod"], False), (["production"], False),
        ]:
            with self.subTest(targets=targets):
                stages = [{"target": target} for target in targets]
                hub = dict(self.platform, pipeline={"api-release": dict(pipe, stages=stages)})
                self.assertEqual(self.platform_schema.is_valid(hub), allowed)

    def test_rejected_cross_project_aliases(self):
        hub = read_fixture(EXAMPLES / "rejected/stage-account-alias.hcl", ["account", "project"])
        self.platform_schema.validate(hub)
        self.assertEqual(conflicting_stage_bindings(hub),
                         {"222222222222": {("api", "dev", "api-development"),
                                           ("web", "prod", "web-production")}})

    def test_rejected_account_environment_bindings(self):
        hub = read_fixture(EXAMPLES / "rejected/account-environment.hcl", ["account", "application", "project"])
        self.platform_schema.validate(hub)
        self.assertEqual(account_environment_mismatches(hub),
                         {("application/research", "prod"): ("development", "dev"),
                          ("application/research", "dev"): ("shared", None)})

    def test_account_environment_binds_every_enrollment(self):
        hub = deepcopy(self.platform)
        for value in ["", "-prod", ["prod"], 1]:
            with self.subTest(value=value):
                hub["account"]["production"]["environment"] = value
                self.assertFalse(self.platform_schema.is_valid(hub))
        hub["account"]["production"]["environment"] = "stage"
        self.platform_schema.validate(hub)
        self.assertIn(("project/forecast", "prod"), account_environment_mismatches(hub))
        del hub["account"]["production"]["environment"]
        self.assertIn(("project/forecast", "prod"), account_environment_mismatches(hub))
        self.assertNotIn("environment", self.platform["account"]["tooling"])

    def test_onboarded_projects_match_their_grants(self):
        projects = sorted((EXAMPLES / "projects").glob("*.hcl"))
        self.assertEqual({path.stem for path in projects}, self.platform["project"].keys())
        for path in projects:
            with self.subTest(project=path.stem):
                project = read_fixture(path, ["deployment", "job", "resource"])
                self.project_schema.validate(project)
                self.assertEqual(project["project"], path.stem)
                entry = self.platform["project"][path.stem]
                for kind in ("deployment", "job"):
                    for label, op in project.get(kind, {}).items():
                        grant = resolve_operation(self.platform, project, kind, label)
                        pipeline = self.platform["pipeline"][grant["pipeline"]]
                        inputs = op.get("inputs", {})
                        if "profile" in inputs:
                            self.assertIn(inputs["profile"], pipeline["allowed_profiles"])
                for name, resource in project.get("resource", {}).items():
                    self.assertIsNone(resource_denial(self.platform, entry, name, resource))

    def test_named_grants_reject_unknown_fields_and_flat_pipeline_lists(self):
        entry = {"repository": "https://git.example.org/test/project"}
        for fields in [
            {"pipelines": []}, {"pipelines": ["api-release"], "jobs": {}},
            {"jobs": {"task": {}}}, {"jobs": {"task": {"uses": "model-training"}}},
            {"jobs": {"task": {"pipeline": "model-training", "service": "status"}}},
            {"deployments": {"release": {"service": "forecast-api"}}},
            {"deployments": {"release": {"pipeline": "api-release", "stages": ["prod"]}}},
        ]:
            with self.subTest(fields=fields):
                platform = dict(self.platform, project={"test": dict(entry, **fields)})
                self.assertFalse(self.platform_schema.is_valid(platform))

    def test_named_grants_check_references_and_kind(self):
        for grants, reason in [
            ({"jobs": {"train": {"pipeline": "missing"}}}, "unknown pipeline"),
            ({"jobs": {"train": {"pipeline": "api-release"}}}, "wrong operation kind"),
            ({"deployments": {"release": {"pipeline": "model-training"}}}, "wrong operation kind"),
            ({"deployments": {"release": {"pipeline": "api-release"}}}, "service must appear"),
            ({"deployments": {"publish": {"pipeline": "public-site", "service": "api"}}},
             "service must appear"),
            ({"jobs": {"x": {"pipeline": "model-training"}},
              "deployments": {"x": {"pipeline": "public-site"}}}, "both a job and a deployment"),
        ]:
            with self.subTest(grants=grants):
                entry = {"repository": "https://git.example.org/test/project", **grants}
                hub = dict(self.platform, project={"test": entry})
                self.platform_schema.validate(hub)
                with self.assertRaisesRegex(ValueError, reason):
                    check_operation_grants(hub)

    def test_overlapping_service_targets_require_the_same_pipeline_and_resolved_route(self):
        hub = deepcopy(self.platform)
        entry = hub["project"]["forecast"]
        # Its second service has a separately authorized production-only route.
        shorter = entry["deployments"]["release-status"]
        self.assertEqual(shorter, {"pipeline": "status-release", "service": "forecast-status"})
        shorter["service"] = "forecast-api"
        with self.assertRaisesRegex(ValueError, "conflicting service routes"):
            check_operation_grants(hub)
        del entry["deployments"]["release-status"]
        second = deepcopy(entry)
        second["repository"] = "https://git.example.org/test/another-service"
        hub["project"]["another-service"] = second
        check_operation_grants(hub)
        hub["account"]["second-dev"] = {"aws_account_id": "555555555555"}
        second["environments"]["dev"] = "second-dev"
        with self.assertRaisesRegex(ValueError, "conflicting service routes"):
            check_operation_grants(hub)
        hub["account"]["second-prod"] = {"aws_account_id": "666666666666"}
        second["environments"]["prod"] = "second-prod"
        check_operation_grants(hub)

    def test_service_project_cannot_override_pipeline_or_target(self):
        bypass = read_fixture(EXAMPLES / "rejected/service-pipeline.hcl", ["deployment"])
        self.assertFalse(self.project_schema.is_valid(bypass))
        del bypass["deployment"]["release"]["uses"]
        self.project_schema.validate(bypass)
        self.assertEqual(resolve_operation(self.platform, bypass, "deployment", "release"),
                         {"pipeline": "api-release", "service": "forecast-api"})
        retarget = read_fixture(EXAMPLES / "rejected/service-retarget.hcl", ["deployment"])
        self.project_schema.validate(retarget)
        with self.assertRaisesRegex(ValueError, "delegated names"):
            resolve_operation(self.platform, retarget, "deployment", "release-status")
        for kind, label in [("job", "release"), ("deployment", "Release"), ("deployment", "unbound")]:
            with self.subTest(kind=kind, label=label):
                project = {"contract_version": retarget["contract_version"], "project": "forecast",
                           kind: {label: {}}}
                self.project_schema.validate(project)
                with self.assertRaisesRegex(ValueError, "no grant"):
                    resolve_operation(self.platform, project, kind, label)

    def test_storage_only_project_selects_approved_offering(self):
        project = read_fixture(EXAMPLES / "projects/reports.hcl", ["resource"])
        self.assertEqual(set(project), {"contract_version", "project", "resource"})
        enrollment = self.platform["project"][project["project"]]
        self.assertNotIn("jobs", enrollment)
        self.assertNotIn("deployments", enrollment)
        grant = enrollment["infrastructure_grants"]["s3-bucket"]
        resource = project["resource"]["results"]
        self.assertIsNone(resource_denial(self.platform, enrollment, "results", resource))
        self.assertIn(resource["environment"], grant["approval_required_in"])
        self.assertIn("dev", grant["environments"])
        self.assertNotIn("dev", grant["approval_required_in"])

    def test_project_naming_examples_share_a_logical_declaration(self):
        declarations = []
        for project, prefix in [("reports", None), ("cost-reports", "finance")]:
            with self.subTest(project=project):
                enrollment = self.platform["project"][project]
                self.assertEqual(enrollment.get("name_prefix"), prefix)
                document = read_fixture(EXAMPLES / "projects" / f"{project}.hcl", ["resource"])
                self.project_schema.validate(document)
                resource = document["resource"]["results"]
                declarations.append(resource)
                for env in ("dev", "prod"):
                    self.assertIsNone(resource_denial(self.platform, enrollment, "results",
                                                      dict(resource, environment=env)))
        self.assertEqual(declarations[0], declarations[1])

    def test_name_prefix_is_one_optional_literal_on_project(self):
        platform = self.platform
        enrollment = platform["project"]["reports"]

        def accepts(fields):
            return self.platform_schema.is_valid(dict(platform, project={"reports": fields}))

        self.assertTrue(accepts(enrollment))
        for prefix in ("a", "0", "finance", "team-42"):
            with self.subTest(valid=prefix):
                self.assertTrue(accepts(dict(enrollment, name_prefix=prefix)))
        for prefix in ("", "-abc", "abc-", "Finance", "a.b", "a/b", "a_b", "a*", "a\n",
                       7, True, None, {"prod": "finance"}):
            with self.subTest(invalid=prefix):
                self.assertFalse(accepts(dict(enrollment, name_prefix=prefix)))
        grant = enrollment["infrastructure_grants"]["s3-bucket"]
        self.assertFalse(accepts(dict(enrollment, infrastructure_grants={
            "s3-bucket": dict(grant, name_prefix="finance")
        })))
        self.assertFalse(self.platform_schema.is_valid(dict(platform, name_prefix="finance")))
        project = read_fixture(EXAMPLES / "projects/reports.hcl", ["resource"])
        self.assertFalse(self.project_schema.is_valid(dict(project, name_prefix="finance")))

    def test_rejected_bucket_requests(self):
        for fixture, field in [
            ("absent-grant", "infrastructure_grants"), ("environment", "environments"),
            ("name", "allowed_names"),
        ]:
            with self.subTest(fixture=fixture):
                project = read_fixture(EXAMPLES / "rejected" / f"bucket-{fixture}.hcl", ["resource"])
                self.project_schema.validate(project)
                enrollment = self.platform["project"][project["project"]]
                ((name, resource),) = project["resource"].items()
                self.assertEqual(resource_denial(self.platform, enrollment, name, resource), field)

    def test_resource_schema_requires_only_the_delegated_fields(self):
        project = read_fixture(EXAMPLES / "rejected/bucket-versioning.hcl", ["resource"])
        self.assertFalse(self.project_schema.is_valid(project))
        resource = project["resource"]["results"]
        self.assertIs(resource.pop("versioning"), True)
        self.project_schema.validate(project)
        for field in ["uses", "environment"]:
            with self.subTest(missing=field):
                value = resource.pop(field)
                self.assertFalse(self.project_schema.is_valid(project))
                resource[field] = value
        for field, value in [
            ("versioning", True), ("versioning", False), ("bucket", "custom-name"),
            ("name_prefix", "finance"), ("account_suffix", "333333333333"),
            ("approval", True), ("on_removal", "retain"), ("inputs", {}),
        ]:
            with self.subTest(undelegated=field, value=value):
                resource[field] = value
                self.assertFalse(self.project_schema.is_valid(project))
                del resource[field]
        project["resource"] = {"*": resource}
        self.assertFalse(self.project_schema.is_valid(project))

    def test_fixed_offering_settings(self):
        offering = self.platform["infrastructure"]["private-bucket"]
        hub = {"contract_version": self.platform["contract_version"], "project": {}}
        settings = self.platform_schema.schema["$defs"]["infrastructure"]["properties"]
        self.assertIs(settings["versioning"]["default"], True)
        for updates, valid in [
            ({}, True), ({"versioning": True}, True), ({"versioning": False}, False),
            ({"visibility": "public"}, False), ({"on_removal": "delete"}, False),
            ({"kind": "unknown"}, False), ({"provider": "project-choice"}, False),
        ]:
            with self.subTest(updates=updates):
                hub["infrastructure"] = {"private-bucket": {**offering, **updates}}
                self.assertEqual(self.platform_schema.is_valid(hub), valid)
        for field in ["kind", "visibility", "on_removal"]:
            with self.subTest(missing=field):
                incomplete = dict(offering)
                del incomplete[field]
                hub["infrastructure"] = {"private-bucket": incomplete}
                self.assertFalse(self.platform_schema.is_valid(hub))

    def test_bucket_grant_shape(self):
        enrollment = self.platform["project"]["reports"]
        grant = enrollment["infrastructure_grants"]["s3-bucket"]

        def accepts(grants):
            hub = {
                "contract_version": self.platform["contract_version"],
                "project": {"reports": {**enrollment, "infrastructure_grants": grants}},
            }
            return self.platform_schema.is_valid(hub)

        self.assertFalse(accepts({"private-bucket": grant}))
        required = {"infrastructure", "environments", "max_per_project"}
        self.assertTrue(accepts({"s3-bucket": {k: grant[k] for k in required}}))
        for field in required:
            with self.subTest(missing=field):
                self.assertFalse(accepts({"s3-bucket": {k: v for k, v in grant.items() if k != field}}))
        for field, values in {
            "infrastructure": [[], ["a", "a"], ["*"]],
            "environments": [[], ["dev", "dev"], ["*"]],
            "allowed_names": [[], ["results", "results"], ["results*"]],
            "approval_required_in": [["*"]],
            "max_per_project": [-1, 1.5, True, "2"],
            "unsupported_restriction": [True],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertFalse(accepts({"s3-bucket": {**grant, field: value}}))
        paused = {**grant, "max_per_project": 0, "approval_required_in": []}
        self.assertTrue(accepts({"s3-bucket": paused}))

    def test_unresolved_grant_references(self):
        enrollment = self.platform["project"]["reports"]
        grant = enrollment["infrastructure_grants"]["s3-bucket"]
        for field, value in [
            ("infrastructure", ["missing-offering"]), ("environments", ["missing-environment"]),
            ("approval_required_in", ["stage"]),
        ]:
            with self.subTest(field=field):
                registration = {**enrollment, "infrastructure_grants": {"s3-bucket": {**grant, field: value}}}
                with self.assertRaisesRegex(ValueError, field):
                    check_grant_references(self.platform, registration)
        with self.assertRaisesRegex(ValueError, "environments"):
            missing = {**enrollment, "environments": {"dev": "missing-account"}}
            check_grant_references(self.platform, missing)

    def test_offering_aliases_share_the_project_kind_grant(self):
        enrollment = self.platform["project"]["reports"]
        grant = enrollment["infrastructure_grants"]["s3-bucket"]
        offerings = dict(self.platform["infrastructure"])
        offerings["second-bucket"] = offerings["private-bucket"]
        platform = {**self.platform, "infrastructure": offerings}
        alias = {"uses": "second-bucket", "environment": "dev"}
        self.assertEqual(resource_denial(platform, enrollment, "results", alias), "infrastructure")
        shared = {**grant, "infrastructure": ["private-bucket", "second-bucket"]}
        del shared["allowed_names"]
        for limit, denial in [(2, None), (0, "max_per_project")]:
            grants = {"s3-bucket": {**shared, "max_per_project": limit}}
            registration = {**enrollment, "infrastructure_grants": grants}
            check_grant_references(platform, registration)
            for offering, environment in [("second-bucket", "dev"), ("private-bucket", "prod")]:
                with self.subTest(offering=offering, environment=environment, limit=limit):
                    resource = {"uses": offering, "environment": environment}
                    actual = resource_denial(platform, registration, "team-chosen", resource)
                    self.assertEqual(actual, denial)

    def test_repository_url(self):
        def accepts(repository, **fields):
            return self.platform_schema.is_valid({
                "contract_version": self.platform["contract_version"],
                "project": {"docs": {"repository": repository, **fields}},
            })

        for url in [
            "https://github.com/example-org/product-docs",
            "https://gitlab.com/example-org/group/subgroup/staff-handbook",
            "https://git.example.com:8443/docs.git",
            "https://[2001:db8::1]:65535/team/project",
            "https://dev.azure.com/example/Product%20Group/_git/Guide",
        ]:
            with self.subTest(valid=url):
                self.assertTrue(accepts(url))
        for url in [
            "product-docs", "example-org/product-docs", "git@example.org:team/repo.git",
            "http://git.example.com/team/repo", "https:///team/repo",
            "https://user:token@git.example.com/team/repo", "https://git.example.com",
            "https://git.example.com:bad/repo", "https://git.example.com:65536/repo",
            "https://git.example.com/team//repo", "https://git.example.com/team/repo/",
            "https://git.example.com/team/../repo", "https://git.example.com/team/%2e./repo",
            "https://git.example.com/team%2Frepo", "https://git.example.com/team%5Crepo",
            "https://git.example.com/team/repo?ref=main", "https://git.example.com/team/repo#tag",
            "https://git.example.com/team\\repo", "https://git.example.com/team/repo\n",
        ]:
            with self.subTest(invalid=url):
                self.assertFalse(accepts(url))
        self.assertFalse(accepts("https://github.com/example-org/product-docs",
                                 organization="example-org"))

    def test_site_retarget_is_an_undelegated_input(self):
        project = read_fixture(EXAMPLES / "rejected" / "retarget.hcl", ["deployment"])
        self.project_schema.validate(project)
        entry = self.platform["project"][project["project"]]
        operation = project["deployment"]["publish"]
        self.assertNotEqual(operation["inputs"]["site"], entry["site"])
        pipeline = self.platform["pipeline"][entry["deployments"]["publish"]["pipeline"]]
        self.assertEqual(operation["inputs"].keys() - set(pipeline["project_inputs"]), {"site"})

    def test_site_ownership_accepts_the_default_and_relative_paths(self):
        sample = read_fixture(EXAMPLES / "site-ownership" / "sites.hcl", ["site"])
        self.platform_schema.validate(dict(self.platform, **sample))
        site = sample["site"]["docs-with-own-origin"]

        def accepts(fields):
            return self.platform_schema.is_valid(dict(self.platform, site={"docs": {"url": site["url"], **fields}}))

        for fields in (
            {},
            {"owned_files": []},
            {"owned_files": ["assets/literal*.js"]},
            {"owned_paths": ["index.html"]},
            {"owned_paths": ["index.html", "assets/**", "*.html", "images/*/small-*.jpg"], "owned_files": ["feed.xml"]},
        ):
            with self.subTest(valid=fields):
                self.assertTrue(accepts(fields))

        for paths in ([], [""], ["**", "**"], ["/assets/**"], ["assets//**"], ["assets/**/"],
                      ["../**"], ["./**"], ["assets\\**"], ["assets/*\n"], ["assets/**.js"],
                      ["assets/a**"], ["assets/***"], ["assets/*[ab]"], ["assets/*?"]):
            with self.subTest(invalid=paths):
                self.assertFalse(accepts({"owned_paths": paths}))


def resolve_references(platform):
    """Check the traversal spelling in the literal conformance examples."""

    def reference(value, namespace):
        match = isinstance(value, Traversal) and re.fullmatch(
            r'\$\{' + namespace + r'(?:\.([\w-]+)|\["([\w.-]+)"\])\}', value)
        if not match:
            raise ValueError(f"expected {namespace} reference, got {value!r}")
        name = match[1] or match[2]
        if name not in platform[namespace]:
            raise ValueError(f"undeclared {namespace} {name}")
        return name

    def scope(record, field, namespace="environment"):
        if field in record:
            record[field] = [reference(item, namespace) for item in record[field]]

    for pipe in platform.get("pipeline", {}).values():
        if "environment" in pipe:
            pipe["environment"] = reference(pipe["environment"], "environment")
    for env in platform["environment"].values():
        env.setdefault("kind", "workload")
    for account in platform["account"].values():
        account["environment"] = reference(account.get("environment"), "environment")
    for app in platform["application"].values():
        scope(app, "supported_environments")
        scope(app, "environments", "account")
        for project in app["projects"].values():
            scope(project, "environments")
            for grant in project.get("infrastructure_grants", {}).values():
                scope(grant, "environments")
                scope(grant, "approval_required_in")
    return platform


class ApplicationContract(unittest.TestCase):
    def test_examples(self):
        for name in ("shared", "custom"):
            folder = EXAMPLES / name
            hub = resolve_references(read_platform(folder))
            validator("platform", version="").validate(hub)
            expected = json.loads((folder / "expected.json").read_text())
            for label, app in hub["application"].items():
                order = [hub["account"][a]["environment"] for a in app["environments"]]
                self.assertEqual(order, expected["applications"][label]["order"])
                for key, project in app["projects"].items():
                    request = read_fixture(folder / "requests" / f"{key}.hcl", ["deployment"])
                    validator("project", version="").validate(request)
                    self.assertEqual(request["project"], key)
                    self.assertEqual(set(project["environments"]), set(expected["projects"][key]["bindings"]))
                    for binding in project["deployments"].values():
                        route = [stage["name"] for stage in hub["pipeline"][binding["pipeline"]]["stage"]]
                        self.assertEqual(route, [e for e in order if e in route])
                        self.assertLessEqual(set(route), set(project["environments"]))

    def test_source_kind_and_closed_shape(self):
        hub = read_platform(EXAMPLES / "custom")
        for wrong in ("omega", "${environment.omega}", Traversal("${account.omega}"), Traversal("${environment.omega.id}"), {"name": "omega"}):
            bad = deepcopy(hub)
            bad["account"]["shared-omega"]["environment"] = wrong
            with self.assertRaises(ValueError):
                resolve_references(bad)
        schema = validator("platform", version="")
        resolved = resolve_references(hub)
        self.assertFalse(schema.is_valid(dict(resolved, project={})))
        app = resolved["application"]["atlas"]
        app["projects"]["atlas-api"]["targets"] = []
        self.assertFalse(schema.is_valid(resolved))

    def test_operator_and_grant(self):
        folder = EXAMPLES / "placements"
        raw = read_platform(folder)
        schema = validator("platform", version="")
        hub = resolve_references(deepcopy(raw))
        schema.validate(hub)
        for request in (folder / "requests").glob("*.hcl"):
            validator("project", version="").validate(read_fixture(request, ["deployment", "resource"]))
        for key in ("environments", "approval_required_in"):
            bad = deepcopy(raw)
            bad["application"]["observations"]["projects"]["gauges"]["infrastructure_grants"]["s3-bucket"][key] = ["eu.live"]
            with self.assertRaises(ValueError):
                resolve_references(bad)
        for changes in ({"region": "eu-west-1"}, {"environments": []}, {"supported_environments": ["eu.live"]}):
            bad = deepcopy(hub)
            bad["application"]["publishing"].update(changes)
            self.assertFalse(schema.is_valid(bad))
        hub["application"]["publishing"]["projects"]["docs"]["infrastructure_grants"] = {}
        self.assertFalse(schema.is_valid(hub))
