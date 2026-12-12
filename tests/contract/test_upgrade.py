"""Exercise contract upgrades using tagged schemas and HCL."""

from copy import deepcopy
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from test_contacts import selected_contacts
from test_workforce import org_scopes

from test_examples import (EXAMPLES, ROOT, account_environment_mismatches, conflicting_stage_bindings,
                           read_fixture, read_platform, resource_denial, validator)


def rename_registries(platform):
    """Apply the owner-side v0.11 renames without changing any grant or target."""
    upgraded = deepcopy(platform)
    renamed = {"onboarding": "projects", "resource_types": "infrastructure"}
    upgraded["registries"] = [renamed.get(key, key) for key in upgraded["registries"]]
    upgraded["project"] = upgraded.pop("onboarding")
    if "resource_type" in upgraded:
        upgraded["infrastructure"] = upgraded.pop("resource_type")
    for project in upgraded["project"].values():
        for grant in project.get("resource_grants", {}).values():
            grant["infrastructure"] = grant.pop("resource_types")
    return rename_grants(upgraded)


def rename_grants(platform):
    upgraded = deepcopy(platform)
    for project in upgraded["project"].values():
        if "resource_grants" in project:
            project["infrastructure_grants"] = project.pop("resource_grants")
    return upgraded


def declare_account_environments(platform):
    """Apply the owner-side v0.14 upgrade: each bound account declares the label it serves."""
    upgraded = deepcopy(platform)
    bindings = [*upgraded.get("project", upgraded.get("onboarding", {})).values(),
                *upgraded.get("application", {}).values()]
    for enrollment in bindings:
        for stage, alias in enrollment.get("environments", {}).items():
            upgraded["account"][alias]["environment"] = stage
    return upgraded


def without_account_environments(platform):
    reverted = deepcopy(platform)
    for account in reverted["account"].values():
        account.pop("environment", None)
    return reverted


def standalone_project(examples, project, kind):
    document = read_fixture(examples / "projects" / f"{project}.hcl", ["deployment", "job"])
    if kind == "job":
        # The released training job can run independently of its sibling deployment.
        del document["deployment"]
    return document


class ReleasedFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkout = TemporaryDirectory()
        cls.addClassCleanup(checkout.cleanup)
        previous = Path(checkout.name)
        archive = subprocess.check_output(
            ["git", "archive", "--format=zip", cls.tag, "examples", "schema"], cwd=ROOT
        )
        with ZipFile(BytesIO(archive)) as release:
            release.extractall(previous)
        cls.previous_examples = previous / "examples"
        cls.previous_platform = read_platform(cls.previous_examples / "platform")
        cls.current_platform = read_platform(EXAMPLES / "platform")
        cls.version = cls.current_platform["contract_version"]
        cls.old_platform_schema = validator("platform", previous)
        cls.old_project_schema = validator("project", previous)
        cls.platform_schema = validator("platform")
        cls.project_schema = validator("project")


class UpgradeFromV040(ReleasedFixtures):
    tag = "v0.4.0"

    def test_old_pipeline_list_requires_explicit_named_grants(self):
        self.old_platform_schema.validate(self.previous_platform)
        bumped = dict(self.previous_platform, contract_version=self.version)
        self.assertFalse(self.platform_schema.is_valid(bumped))
        self.platform_schema.validate(self.current_platform)

    def test_deployment_only_and_job_only_keep_their_operations(self):
        for project, kind, label in [("docs", "deployment", "publish"), ("forecast", "job", "train")]:
            with self.subTest(project=project, kind=kind):
                old = standalone_project(self.previous_examples, project, kind)
                new = standalone_project(EXAMPLES, project, kind)
                self.old_project_schema.validate(old)
                self.assertFalse(self.project_schema.is_valid(old))
                self.project_schema.validate(new)
                pipeline = old[kind][label].pop("uses")
                self.assertEqual(new, dict(old, contract_version=self.version))
                enrollment = self.current_platform["project"][project]
                self.assertEqual(enrollment[kind + "s"][label]["pipeline"], pipeline)
                self.assertIn(pipeline, self.previous_platform["onboarding"][project]["pipelines"])
                self.assertEqual(self.current_platform["pipeline"][pipeline],
                                 self.previous_platform["pipeline"][pipeline])

    def test_existing_enrollments_gain_no_bucket_rights(self):
        resource = {"uses": "private-bucket", "environment": "dev"}
        for project in self.previous_platform["onboarding"]:
            with self.subTest(project=project):
                enrollment = self.current_platform["project"][project]
                self.assertNotIn("infrastructure_grants", enrollment)
                self.assertEqual(resource_denial(self.current_platform, enrollment, "results", resource),
                                 "infrastructure_grants")

    def test_old_reader_rejects_new_restriction_even_at_old_version(self):
        # Keep the old version and all other old fields to isolate the unsupported rule.
        enrollment = dict(self.previous_platform["onboarding"]["forecast"])
        enrollment["resource_grants"] = self.current_platform["project"]["reports"]["infrastructure_grants"]
        hub = dict(self.previous_platform, onboarding={"forecast": enrollment})
        errors = list(self.old_platform_schema.iter_errors(hub))
        self.assertEqual(len(errors), 1)
        self.assertEqual(list(errors[0].path), ["onboarding", "forecast"])
        self.assertEqual(errors[0].validator, "additionalProperties")
        self.assertIn("resource_grants", errors[0].message)


class NamedOperationUpgrade:
    """Conformance shared by the two releases with repository-wide pipeline lists."""

    def test_rebind_or_retire_shared_stage_before_upgrading(self):
        old = self.previous_platform
        self.old_platform_schema.validate(old)
        self.assertFalse(self.old_platform_schema.is_valid(self.current_platform))
        bindings = {(project, "dev", "development") for project in self.dev_projects}
        bindings.add(("reports", "stage", "development"))
        self.assertEqual(conflicting_stage_bindings(old), {"222222222222": bindings})
        for resolution in ["rebind", "retire"]:
            with self.subTest(resolution=resolution):
                migrated = deepcopy(self.current_platform)
                migrated["project"] = {name: migrated["project"][name] for name in old["onboarding"]}
                candidate = deepcopy(migrated)
                candidate["project"]["reports"]["environments"] = deepcopy(
                    old["onboarding"]["reports"]["environments"])
                environments = candidate["project"]["reports"]["environments"]
                self.assertEqual(conflicting_stage_bindings(candidate), conflicting_stage_bindings(old))
                if resolution == "rebind":
                    environments["stage"] = "staging"
                    self.assertEqual(candidate, migrated)
                else:
                    del environments["stage"]
                self.platform_schema.validate(candidate)
                self.assertEqual(conflicting_stage_bindings(candidate), {})
                enrollment = candidate["project"]["reports"]
                for environment in ["dev", "prod"]:
                    bucket = {"uses": "private-bucket", "environment": environment}
                    self.assertIsNone(resource_denial(candidate, enrollment, "results", bucket))

    def test_custom_service_target_requires_explicit_rebinding(self):
        platform = deepcopy(self.previous_platform)
        platform["onboarding"] = {"forecast": platform["onboarding"]["forecast"]}
        route = platform["pipeline"]["api-release"]["stages"]
        enrollment = platform["onboarding"]["forecast"]["environments"]
        route[0]["target"] = "development-team"
        enrollment["development-team"] = enrollment.pop("dev")
        self.old_platform_schema.validate(platform)
        platform["contract_version"] = self.version
        del platform["onboarding"]["forecast"]["pipelines"]
        platform["onboarding"]["forecast"]["deployments"] = {
            "release": {"pipeline": "api-release", "service": "forecast-api"}
        }
        platform = rename_registries(platform)
        self.assertFalse(self.platform_schema.is_valid(platform))

        route = platform["pipeline"]["api-release"]["stages"]
        enrollment = platform["project"]["forecast"]["environments"]
        route[0]["target"] = "dev"
        enrollment["dev"] = enrollment.pop("development-team")
        self.platform_schema.validate(platform)
        self.assertEqual(conflicting_stage_bindings(platform), {})
        self.assertEqual(route, self.previous_platform["pipeline"]["api-release"]["stages"])

    def test_migrate_operations_with_owner_review_and_preserve_resource_grants(self):
        old_platform = self.previous_platform
        bumped = dict(old_platform, contract_version=self.version)
        self.assertFalse(self.platform_schema.is_valid(bumped))
        self.assertFalse(self.old_platform_schema.is_valid(
            dict(self.current_platform, contract_version=old_platform["contract_version"])))
        for path in (self.previous_examples / "projects").glob("*.hcl"):
            with self.subTest(project=path.stem):
                blocks = ["deployment", "job", "resource"]
                old = read_fixture(path, blocks)
                new = read_fixture(EXAMPLES / "projects" / path.name, blocks)
                self.old_project_schema.validate(old)
                self.project_schema.validate(new)
                enrollment = self.current_platform["project"][path.stem]
                released = rename_registries(old_platform)["project"][path.stem]
                for field in ["repository", "site", "infrastructure_grants", "name_prefix", "image_sources"]:
                    self.assertEqual(enrollment.get(field), released.get(field), field)
                self.assertEqual(new.get("resource"), old.get("resource"))
                if "deployment" in old or "job" in old:
                    self.assertFalse(self.project_schema.is_valid(dict(old, contract_version=self.version)))
                    self.assertFalse(self.old_project_schema.is_valid(
                        dict(new, contract_version=old["contract_version"])))
                else:
                    self.assertEqual(new, dict(old, contract_version=self.version))
                for kind in ["deployment", "job"]:
                    for name, op in old.get(kind, {}).items():
                        pipeline = op.pop("uses")
                        self.assertIn(pipeline, released["pipelines"])
                        self.assertEqual(enrollment[kind + "s"][name]["pipeline"], pipeline)
                        self.assertEqual(new[kind][name], op)


class UpgradeFromV050(NamedOperationUpgrade, ReleasedFixtures):
    tag = "v0.5.0"
    dev_projects = ("forecast", "reports")

    def test_released_schema_rejects_the_new_onboarding_setting(self):
        hub = deepcopy(self.previous_platform)
        hub["onboarding"]["reports"]["name_prefix"] = "finance"
        errors = list(self.old_platform_schema.iter_errors(hub))
        self.assertEqual(len(errors), 1)
        self.assertEqual(list(errors[0].path), ["onboarding", "reports"])
        self.assertEqual(errors[0].validator, "additionalProperties")
        self.assertIn("name_prefix", errors[0].message)


class UpgradeFromV060(NamedOperationUpgrade, ReleasedFixtures):
    tag = "v0.6.0"
    dev_projects = ("cost-reports", "forecast", "reports")

    def test_prefixed_resource_enrollment_only_drops_empty_pipeline_list(self):
        old = rename_registries(self.previous_platform)["project"]["cost-reports"]
        self.assertEqual(old["name_prefix"], "finance")
        self.assertEqual(old.pop("pipelines"), [])
        self.assertEqual(self.current_platform["project"]["cost-reports"], old)


def without_contacts(platform):
    """Remove the optional v0.9.0 example additions for historical comparisons."""
    platform = deepcopy(platform)
    platform["registries"].remove("contacts")
    del platform["primary_contact"], platform["alternate_contact"], platform["account"]["management"]
    scopes = list(platform["account"].values())
    for root in platform["organization"].values():
        scopes.extend(node for _, node in org_scopes(root))
    for scope in scopes:
        for field in ("primary_contact", "contacts", "unmanaged_contacts"):
            scope.pop(field, None)
    return platform


class UpgradeFromV070(ReleasedFixtures):
    tag = "v0.7.0"

    def test_registry_rename_upgrade_keeps_existing_platform_and_project_grants(self):
        upgraded = declare_account_environments(
            dict(rename_registries(self.previous_platform), contract_version=self.version))
        self.platform_schema.validate(upgraded)
        current = without_contacts(self.current_platform)
        for kind in ("organization", "managed_group"):
            del current[kind]
        for registry in ("organizations", "identities"):
            current["registries"].remove(registry)
        del current["account"]["production"]["access"]
        self.assertEqual(upgraded, current)
        for path in (self.previous_examples / "projects").glob("*.hcl"):
            with self.subTest(project=path.stem):
                blocks = ["deployment", "job", "resource"]
                old = read_fixture(path, blocks)
                new = read_fixture(EXAMPLES / "projects" / path.name, blocks)
                self.project_schema.validate(new)
                self.assertEqual(new, dict(old, contract_version=self.version))

    def test_old_reader_rejects_nested_access_and_rosters_at_old_version(self):
        for registry in ("organizations", "identities"):
            with self.subTest(registry=registry):
                hub = deepcopy(self.previous_platform)
                hub["registries"].append(registry)
                self.assertFalse(self.old_platform_schema.is_valid(hub))
        for field, expected in (("account", "access"), ("organization", "organization"),
                                ("managed_group", "managed_group")):
            with self.subTest(field=field):
                current = without_account_environments(without_contacts(self.current_platform))
                hub = dict(self.previous_platform, **{field: current[field]})
                errors = list(self.old_platform_schema.iter_errors(hub))
                self.assertEqual(len(errors), 1)
                self.assertIn(expected, errors[0].message)


class UpgradeFromV080(ReleasedFixtures):
    tag = "v0.8.0"

    def test_registry_rename_upgrade_preserves_policy_and_selects_no_contacts(self):
        self.old_platform_schema.validate(self.previous_platform)
        upgraded = declare_account_environments(
            dict(rename_registries(self.previous_platform), contract_version=self.version))
        self.platform_schema.validate(upgraded)
        self.assertEqual(upgraded, without_contacts(self.current_platform))
        for alias, path in (("production", ()), ("tooling", ("Other",)), ("development", ("Workloads", "Research")),
                            ("staging", ("Workloads", "Research"))):
            with self.subTest(alias=alias):
                self.assertEqual(selected_contacts(upgraded, alias, path), {})
        self.assertEqual(selected_contacts(upgraded, "tooling", (), management=True), {})
        for path in sorted((self.previous_examples / "projects").glob("*.hcl")):
            with self.subTest(project=path.stem):
                kinds = ["deployment", "job", "resource"]
                old = read_fixture(path, kinds)
                self.old_project_schema.validate(old)
                new = dict(old, contract_version=self.version)
                self.project_schema.validate(new)
                self.assertEqual(new, read_fixture(EXAMPLES / "projects" / path.name, kinds))

    def test_old_reader_rejects_contact_fields_at_its_own_version(self):
        for field in ("account", "organization", "primary_contact", "alternate_contact", "registries"):
            with self.subTest(field=field):
                candidate = dict(self.previous_platform, **{field: self.current_platform[field]})
                self.assertFalse(self.old_platform_schema.is_valid(candidate))


class UpgradeFromV090(ReleasedFixtures):
    tag = "v0.9.0"

    def test_registry_rename_upgrade_preserves_declared_ownership(self):
        self.old_platform_schema.validate(self.previous_platform)
        upgraded = declare_account_environments(
            dict(rename_registries(self.previous_platform), contract_version=self.version))
        self.platform_schema.validate(upgraded)
        self.assertEqual(upgraded, self.current_platform)
        for path in sorted((self.previous_examples / "projects").glob("*.hcl")):
            with self.subTest(project=path.stem):
                kinds = ["deployment", "job", "resource"]
                old = read_fixture(path, kinds)
                self.old_project_schema.validate(old)
                new = dict(old, contract_version=self.version)
                self.project_schema.validate(new)
                self.assertEqual(new, read_fixture(EXAMPLES / "projects" / path.name, kinds))

    def test_old_reader_rejects_wildcards(self):
        hub = deepcopy(self.previous_platform)
        hub["site"]["product-docs"]["owned_paths"] = ["**"]
        self.assertFalse(self.old_platform_schema.is_valid(hub))

    def test_whole_directory_default_requires_the_new_contract(self):
        hub = deepcopy(self.previous_platform)
        del hub["site"]["product-docs"]["owned_files"]
        self.assertFalse(self.old_platform_schema.is_valid(hub))
        self.platform_schema.validate(dict(rename_registries(hub), contract_version=self.version))


class UpgradeFromV0100(ReleasedFixtures):
    tag = "v0.10.0"

    def test_registry_rename_preserves_policy_and_repository_requests(self):
        self.old_platform_schema.validate(self.previous_platform)
        bumped = dict(self.previous_platform, contract_version=self.version)
        self.assertFalse(self.platform_schema.is_valid(bumped))
        renamed = declare_account_environments(rename_registries(bumped))
        self.platform_schema.validate(renamed)
        self.assertEqual(renamed, self.current_platform)
        self.assertFalse(self.old_platform_schema.is_valid(
            dict(renamed, contract_version=self.previous_platform["contract_version"])))
        for path in (self.previous_examples / "projects").glob("*.hcl"):
            with self.subTest(project=path.stem):
                kinds = ["deployment", "job", "resource"]
                original = read_fixture(path, kinds)
                self.old_project_schema.validate(original)
                upgraded = dict(original, contract_version=self.version)
                self.project_schema.validate(upgraded)
                self.assertEqual(upgraded, read_fixture(EXAMPLES / "projects" / path.name, kinds))


class UpgradeFromV0110(ReleasedFixtures):
    tag = "v0.11.0"

    def test_rename_only_preserves_existing_policy_and_requests(self):
        self.old_platform_schema.validate(self.previous_platform)
        old = dict(self.previous_platform, contract_version=self.version)
        self.assertFalse(self.platform_schema.is_valid(old))
        self.assertEqual(declare_account_environments(rename_grants(old)), self.current_platform)
        self.platform_schema.validate(rename_grants(old))
        self.assertFalse(self.old_platform_schema.is_valid(
            dict(self.current_platform, contract_version="0.11.0")))
        for path in self.previous_examples.joinpath("projects").glob("*.hcl"):
            blocks = ["deployment", "job", "resource"]
            project = read_fixture(path, blocks)
            self.old_project_schema.validate(project)
            self.assertEqual(dict(project, contract_version=self.version),
                             read_fixture(EXAMPLES / "projects" / path.name, blocks))


class UpgradeManagedHostingFromV0120(ReleasedFixtures):
    tag = "v0.12.0"

    def test_default_origin_keeps_project_request_and_moves_owner_authority(self):
        blocks = ["account", "site", "project", "pipeline", "infrastructure"]
        fixture = "managed-static-site"
        old = read_fixture(self.previous_examples / fixture / "platform.hcl", blocks)
        self.old_platform_schema.validate(old)
        bumped = dict(old, contract_version=self.version)
        self.assertFalse(self.platform_schema.is_valid(bumped))
        offers = bumped["infrastructure"]
        old_origin = offers["public-static-site"]["origin"]
        offers["public-static-site"]["origin"] = {"uses": old_origin}
        del offers[old_origin]["site_origin"]
        grant = bumped["project"]["docs"]["infrastructure_grants"]["s3-bucket"]
        grant["dependencies"] = {"public-static-site": grant.pop("infrastructure")}
        bumped = declare_account_environments(bumped)
        self.platform_schema.validate(bumped)
        self.assertEqual(bumped, read_fixture(EXAMPLES / fixture / "platform.hcl", blocks))
        project = read_fixture(self.previous_examples / fixture / "project.hcl", ["resource", "deployment"])
        self.old_project_schema.validate(project)
        self.assertEqual(dict(project, contract_version=self.version),
                         read_fixture(EXAMPLES / fixture / "project.hcl", ["resource", "deployment"]))


class UpgradeFromV0130(ReleasedFixtures):
    tag = "v0.13.0"

    def test_bound_accounts_declare_the_environment_they_already_serve(self):
        self.old_platform_schema.validate(self.previous_platform)
        bumped = dict(self.previous_platform, contract_version=self.version)
        self.platform_schema.validate(bumped)
        self.assertEqual(account_environment_mismatches(bumped),
                         {("project/forecast", "dev"): ("development", None),
                          ("project/forecast", "prod"): ("production", None),
                          ("project/reports", "dev"): ("development", None),
                          ("project/reports", "stage"): ("staging", None),
                          ("project/reports", "prod"): ("production", None),
                          ("project/cost-reports", "dev"): ("development", None),
                          ("project/cost-reports", "prod"): ("production", None)})
        upgraded = declare_account_environments(bumped)
        self.assertEqual(upgraded, self.current_platform)
        self.assertEqual(account_environment_mismatches(upgraded), {})
        self.assertNotIn("environment", upgraded["account"]["tooling"])
        self.assertFalse(self.old_platform_schema.is_valid(
            dict(upgraded, contract_version=self.previous_platform["contract_version"])))
        research = dict(read_platform(self.previous_examples / "applications"), contract_version=self.version)
        self.assertEqual(set(account_environment_mismatches(research)),
                         {("application/research", "dev"), ("application/research", "prod"),
                          ("application/analytics", "prod")})
        self.assertEqual(declare_account_environments(research), read_platform(EXAMPLES / "applications"))
        for path in sorted((self.previous_examples / "projects").glob("*.hcl")):
            with self.subTest(project=path.stem):
                kinds = ["deployment", "job", "resource"]
                old = read_fixture(path, kinds)
                self.old_project_schema.validate(old)
                self.assertEqual(dict(old, contract_version=self.version),
                                 read_fixture(EXAMPLES / "projects" / path.name, kinds))


class UpgradeFromV0140(ReleasedFixtures):
    tag = "v0.14.0"

    def test_literal_declarations_change_only_their_version(self):
        self.old_platform_schema.validate(self.previous_platform)
        self.assertEqual(dict(self.previous_platform, contract_version=self.version), self.current_platform)
        self.platform_schema.validate(self.current_platform)
        self.assertEqual(dict(read_platform(self.previous_examples / "applications"), contract_version=self.version),
                         read_platform(EXAMPLES / "applications"))
        for path in sorted((self.previous_examples / "projects").glob("*.hcl")):
            with self.subTest(project=path.stem):
                kinds = ["deployment", "job", "resource"]
                old = read_fixture(path, kinds)
                self.old_project_schema.validate(old)
                self.assertEqual(dict(old, contract_version=self.version),
                                 read_fixture(EXAMPLES / "projects" / path.name, kinds))
