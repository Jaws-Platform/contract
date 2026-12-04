"""Check the public fixtures. Runtime authorization belongs to each executor."""

import json
from copy import deepcopy
from pathlib import Path
import unittest

import hcl2
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
REGISTRIES = {
    "accounts": "account", "access": "account_access", "pipelines": "pipeline", "profiles": "profile",
    "sites": "site", "resource_types": "resource_type", "onboarding": "onboarding",
}


def read_fixture(path, block_types):
    """Normalize the labeled blocks in these literal HCL example files."""
    with path.open(encoding="utf-8") as source:
        document = hcl2.load(source)
    for kind in document.keys() & set(block_types):
        entries = {}
        for block in document[kind]:
            ((label, fields),) = block.items()
            if label in entries:
                raise ValueError(f"{path}: duplicate {kind} {label}")
            entries[label] = fields
        document[kind] = entries
    return document


def read_platform(folder):
    platform = read_fixture(folder / "platform.hcl", REGISTRIES.values())
    for name in platform["registries"]:
        kind = REGISTRIES[name]
        fragment = read_fixture(folder / "registries" / f"{name}.hcl", [kind])
        if set(fragment) != {kind} or kind in platform:
            raise ValueError(f"Expected a single source of {kind} blocks in {name}.hcl")
        platform.update(fragment)
    return platform


def validator(kind, root=ROOT):
    schema = json.loads((root / "schema" / f"{kind}.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def conflicting_stage_bindings(platform):
    """Describe the physical accounts used for multiple stages in an example."""
    assignments = {}
    for project, enrollment in platform["onboarding"].items():
        for stage, alias in enrollment.get("environments", {}).items():
            account_id = platform["account"][alias]["aws_account_id"]
            assignments.setdefault(account_id, set()).add((project, stage, alias))
    return {account_id: bindings for account_id, bindings in assignments.items()
            if len({stage for _, stage, _ in bindings}) > 1}


def check_grant_references(platform, enrollment):
    """Check the grant references that normalized JSON Schema cannot resolve."""
    for kind, grant in enrollment.get("resource_grants", {}).items():
        for label in grant["resource_types"]:
            offering = platform.get("resource_type", {}).get(label)
            if not offering or offering["kind"] != kind:
                raise ValueError(f"resource_types: {label} must be a registered {kind} offering")
        for env in grant["environments"]:
            account = enrollment.get("environments", {}).get(env)
            if account not in platform.get("account", {}):
                raise ValueError(f"environments: {env} must map to a registered account")
        for env in grant.get("approval_required_in", []):
            if env not in grant["environments"]:
                raise ValueError(f"approval_required_in: {env} must be a granted environment")


def check_access_accounts(platform):
    """Resolve account aliases in workforce grants; live OU and identity lookup belongs to Core."""
    for name, grant in platform.get("account_access", {}).items():
        account = grant["scope"].get("account")
        if account is not None and account not in platform.get("account", {}):
            raise ValueError(f"account_access.{name}.scope.account: unknown account {account!r}")


def check_operation_grants(platform):
    """Check workload kinds and resolved service routes across the example platform."""
    deployment_kinds = {"site-publish", "private-site", "container-service", "databricks-workspace"}
    target_authority = {}
    for entry in platform["onboarding"].values():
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
                        alias = entry["environments"][target]
                        route.append((target, platform["account"][alias]["aws_account_id"]))
                    for _, account_id in route:
                        key = (account_id, grant["service"])
                        if target_authority.setdefault(key, (pipeline, route)) != (pipeline, route):
                            raise ValueError("conflicting service routes")


def resource_denial(platform, enrollment, name, resource):
    """Return the static grant field denying a new request, before live apply checks."""
    offering = platform.get("resource_type", {}).get(resource["uses"])
    if offering is None:
        return "uses"
    grant = enrollment.get("resource_grants", {}).get(offering["kind"])
    if grant is None:
        return "resource_grants"
    if resource["uses"] not in grant["resource_types"]:
        return "resource_types"
    if resource["environment"] not in grant["environments"]:
        return "environments"
    if "allowed_names" in grant and name not in grant["allowed_names"]:
        return "allowed_names"
    if grant["max_per_project"] == 0:
        return "max_per_project"
    return None


def resolve_operation(platform, project, kind, name):
    """Resolve the example operation exactly as its owner bound it."""
    enrollment = platform["onboarding"][project["project"]]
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
        check_access_accounts(hub)
        check_operation_grants(hub)
        for registration in hub["onboarding"].values():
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

    def test_example_workforce_grants(self):
        access = self.platform["account_access"]
        self.assertEqual(access, {
            "company-audit": {"group": "Cloud Auditors", "permission_set": "read_only",
                              "scope": {"organization": True}},
            "research-operators": {"group": "Research Operators", "permission_set": "administrator",
                                   "scope": {"ou": ["Workloads", "Research"]}},
            "production-review": {"user": "reviewer@example.org", "permission_set": "read_only",
                                  "scope": {"account": "production"}},
        })
        bad = deepcopy(self.platform)
        bad["account_access"]["production-review"]["scope"] = {"account": "unregistered"}
        with self.assertRaisesRegex(ValueError, "production-review.scope.account: unknown account"):
            check_access_accounts(bad)

    def test_workforce_requires_one_named_principal_and_standard_permission_set(self):
        fields = {"scope": {"account": "production"}, "permission_set": "read_only"}
        invalid = [
            fields, dict(fields, group="Staff", user="dev@example.org"),
            dict(fields, group="Staff", permission_set="developer"),
            dict(fields, group="Staff", permission_set="AdministratorAccess"),
            dict(fields, group="Staff", profile="gpu-small"), dict(fields, group="Staff", policy="*"),
            {"group": "Staff", "scope": {"account": "production"}},
            {"group": "Staff", "permission_set": "administrator"},
        ]
        for key in ("user", "group"):
            for value in ("", " ", " Staff", "Staff ", "Staff\nNext", "Ops\x85Staff", "Eng*", "?", ["Staff"]):
                invalid.append(dict(fields, **{key: value}))
        for grant in invalid:
            with self.subTest(grant=grant):
                self.assertFalse(self.platform_schema.is_valid(
                    dict(self.platform, account_access={"invalid": grant})))

    def test_workforce_requires_one_exact_scope(self):
        grant = self.platform["account_access"]["company-audit"]
        for scope in [
            {}, {"organization": False}, {"organization": 1}, {"organization": "true"},
            {"account": "production", "ou": ["Research"]}, {"organization": True, "account": "production"},
            {"account": "*"}, {"environment": "prod"}, {"ou": "Workloads/Research"}, {"ou": []},
            {"ou": [""]}, {"ou": ["Workloads", "  "]}, {"ou": ["*"]}, {"ou": ["Workloads", "R?"]},
        ]:
            with self.subTest(scope=scope):
                bad = dict(grant, scope=scope)
                self.assertFalse(self.platform_schema.is_valid(dict(self.platform, account_access={"invalid": bad})))

    def test_project_cannot_declare_workforce_access(self):
        project = read_fixture(EXAMPLES / "rejected/account-access.hcl", ["account_access"])
        errors = list(self.project_schema.iter_errors(project))
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].validator, "additionalProperties")
        self.assertIn("account_access", errors[0].message)

    def test_rejected_cross_project_aliases(self):
        hub = read_fixture(EXAMPLES / "rejected/stage-account-alias.hcl", ["account", "onboarding"])
        self.platform_schema.validate(hub)
        self.assertEqual(conflicting_stage_bindings(hub),
                         {"222222222222": {("api", "dev", "api-development"),
                                           ("web", "prod", "web-production")}})

    def test_onboarded_projects_match_their_grants(self):
        projects = sorted((EXAMPLES / "projects").glob("*.hcl"))
        self.assertEqual({path.stem for path in projects}, self.platform["onboarding"].keys())
        for path in projects:
            with self.subTest(project=path.stem):
                project = read_fixture(path, ["deployment", "job", "resource"])
                self.project_schema.validate(project)
                self.assertEqual(project["project"], path.stem)
                entry = self.platform["onboarding"][path.stem]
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
                platform = dict(self.platform, onboarding={"test": dict(entry, **fields)})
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
                hub = dict(self.platform, onboarding={"test": entry})
                self.platform_schema.validate(hub)
                with self.assertRaisesRegex(ValueError, reason):
                    check_operation_grants(hub)

    def test_overlapping_service_targets_require_the_same_pipeline_and_resolved_route(self):
        hub = deepcopy(self.platform)
        entry = hub["onboarding"]["forecast"]
        # Its second service has a separately authorized production-only route.
        shorter = entry["deployments"]["release-status"]
        self.assertEqual(shorter, {"pipeline": "status-release", "service": "forecast-status"})
        shorter["service"] = "forecast-api"
        with self.assertRaisesRegex(ValueError, "conflicting service routes"):
            check_operation_grants(hub)
        del entry["deployments"]["release-status"]
        second = deepcopy(entry)
        second["repository"] = "https://git.example.org/test/another-service"
        hub["onboarding"]["another-service"] = second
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
        enrollment = self.platform["onboarding"][project["project"]]
        self.assertNotIn("jobs", enrollment)
        self.assertNotIn("deployments", enrollment)
        grant = enrollment["resource_grants"]["s3-bucket"]
        resource = project["resource"]["results"]
        self.assertIsNone(resource_denial(self.platform, enrollment, "results", resource))
        self.assertIn(resource["environment"], grant["approval_required_in"])
        self.assertIn("dev", grant["environments"])
        self.assertNotIn("dev", grant["approval_required_in"])

    def test_project_naming_examples_share_a_logical_declaration(self):
        declarations = []
        for project, prefix in [("reports", None), ("cost-reports", "finance")]:
            with self.subTest(project=project):
                enrollment = self.platform["onboarding"][project]
                self.assertEqual(enrollment.get("name_prefix"), prefix)
                document = read_fixture(EXAMPLES / "projects" / f"{project}.hcl", ["resource"])
                self.project_schema.validate(document)
                resource = document["resource"]["results"]
                declarations.append(resource)
                for env in ("dev", "prod"):
                    self.assertIsNone(resource_denial(self.platform, enrollment, "results",
                                                      dict(resource, environment=env)))
        self.assertEqual(declarations[0], declarations[1])

    def test_name_prefix_is_one_optional_literal_on_onboarding(self):
        platform = self.platform
        enrollment = platform["onboarding"]["reports"]

        def accepts(fields):
            return self.platform_schema.is_valid(dict(platform, onboarding={"reports": fields}))

        self.assertTrue(accepts(enrollment))
        for prefix in ("a", "0", "finance", "team-42"):
            with self.subTest(valid=prefix):
                self.assertTrue(accepts(dict(enrollment, name_prefix=prefix)))
        for prefix in ("", "-abc", "abc-", "Finance", "a.b", "a/b", "a_b", "a*", "a\n",
                       7, True, None, {"prod": "finance"}):
            with self.subTest(invalid=prefix):
                self.assertFalse(accepts(dict(enrollment, name_prefix=prefix)))
        grant = enrollment["resource_grants"]["s3-bucket"]
        self.assertFalse(accepts(dict(enrollment, resource_grants={
            "s3-bucket": dict(grant, name_prefix="finance")
        })))
        self.assertFalse(self.platform_schema.is_valid(dict(platform, name_prefix="finance")))
        project = read_fixture(EXAMPLES / "projects/reports.hcl", ["resource"])
        self.assertFalse(self.project_schema.is_valid(dict(project, name_prefix="finance")))

    def test_rejected_bucket_requests(self):
        for fixture, field in [
            ("absent-grant", "resource_grants"), ("environment", "environments"),
            ("name", "allowed_names"),
        ]:
            with self.subTest(fixture=fixture):
                project = read_fixture(EXAMPLES / "rejected" / f"bucket-{fixture}.hcl", ["resource"])
                self.project_schema.validate(project)
                enrollment = self.platform["onboarding"][project["project"]]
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
        offering = self.platform["resource_type"]["private-bucket"]
        hub = {"contract_version": self.platform["contract_version"], "onboarding": {}}
        settings = self.platform_schema.schema["$defs"]["resource_type"]["properties"]
        self.assertIs(settings["versioning"]["default"], True)
        for updates, valid in [
            ({}, True), ({"versioning": True}, True), ({"versioning": False}, False),
            ({"visibility": "public"}, False), ({"on_removal": "delete"}, False),
            ({"kind": "unknown"}, False), ({"provider": "project-choice"}, False),
        ]:
            with self.subTest(updates=updates):
                hub["resource_type"] = {"private-bucket": {**offering, **updates}}
                self.assertEqual(self.platform_schema.is_valid(hub), valid)
        for field in ["kind", "visibility", "on_removal"]:
            with self.subTest(missing=field):
                incomplete = dict(offering)
                del incomplete[field]
                hub["resource_type"] = {"private-bucket": incomplete}
                self.assertFalse(self.platform_schema.is_valid(hub))

    def test_bucket_grant_shape(self):
        enrollment = self.platform["onboarding"]["reports"]
        grant = enrollment["resource_grants"]["s3-bucket"]

        def accepts(grants):
            hub = {
                "contract_version": self.platform["contract_version"],
                "onboarding": {"reports": {**enrollment, "resource_grants": grants}},
            }
            return self.platform_schema.is_valid(hub)

        self.assertFalse(accepts({"private-bucket": grant}))
        required = {"resource_types", "environments", "max_per_project"}
        self.assertTrue(accepts({"s3-bucket": {k: grant[k] for k in required}}))
        for field in required:
            with self.subTest(missing=field):
                self.assertFalse(accepts({"s3-bucket": {k: v for k, v in grant.items() if k != field}}))
        for field, values in {
            "resource_types": [[], ["a", "a"], ["*"]],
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
        enrollment = self.platform["onboarding"]["reports"]
        grant = enrollment["resource_grants"]["s3-bucket"]
        for field, value in [
            ("resource_types", ["missing-offering"]), ("environments", ["missing-environment"]),
            ("approval_required_in", ["stage"]),
        ]:
            with self.subTest(field=field):
                registration = {**enrollment, "resource_grants": {"s3-bucket": {**grant, field: value}}}
                with self.assertRaisesRegex(ValueError, field):
                    check_grant_references(self.platform, registration)
        with self.assertRaisesRegex(ValueError, "environments"):
            missing = {**enrollment, "environments": {"dev": "missing-account"}}
            check_grant_references(self.platform, missing)

    def test_offering_aliases_share_the_project_kind_grant(self):
        enrollment = self.platform["onboarding"]["reports"]
        grant = enrollment["resource_grants"]["s3-bucket"]
        offerings = dict(self.platform["resource_type"])
        offerings["second-bucket"] = offerings["private-bucket"]
        platform = {**self.platform, "resource_type": offerings}
        alias = {"uses": "second-bucket", "environment": "dev"}
        self.assertEqual(resource_denial(platform, enrollment, "results", alias), "resource_types")
        shared = {**grant, "resource_types": ["private-bucket", "second-bucket"]}
        del shared["allowed_names"]
        for limit, denial in [(2, None), (0, "max_per_project")]:
            grants = {"s3-bucket": {**shared, "max_per_project": limit}}
            registration = {**enrollment, "resource_grants": grants}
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
                "onboarding": {"docs": {"repository": repository, **fields}},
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
        entry = self.platform["onboarding"][project["project"]]
        operation = project["deployment"]["publish"]
        self.assertNotEqual(operation["inputs"]["site"], entry["site"])
        pipeline = self.platform["pipeline"][entry["deployments"]["publish"]["pipeline"]]
        self.assertEqual(operation["inputs"].keys() - set(pipeline["project_inputs"]), {"site"})
