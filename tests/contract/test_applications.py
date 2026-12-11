"""Cross-registry placement, project scope and presentation metadata."""

from copy import deepcopy
import unittest

from test_examples import (
    EXAMPLES, check_grant_references, conflicting_stage_bindings, project_environments,
    read_fixture, read_platform, resource_denial, validator,
)
from test_workforce import check_workforce_references, grants_for_account, placed_accounts


class ApplicationPlacement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = validator("platform")

    def setUp(self):
        self.platform = read_platform(EXAMPLES / "applications")
        self.root = self.platform["organization"]["company"]
        self.science = self.root["ou"]["Workloads"]["ou"]["Science"]
        self.app = self.platform["application"]["research"]
        self.datasets = self.platform["project"]["datasets"]

    def test_project_selects_only_its_approved_targets(self):
        self.schema.validate(self.platform)
        self.assertEqual(conflicting_stage_bindings(self.platform), {})
        check_workforce_references(self.platform)
        project = read_fixture(EXAMPLES / "applications/project.hcl", ["resource"])
        validator("project").validate(project)
        self.assertEqual(self.platform["project"][project["project"]], self.datasets)
        check_grant_references(self.platform, self.datasets)
        self.assertIsNone(resource_denial(self.platform, self.datasets, "inputs", project["resource"]["inputs"]))
        models = self.platform["project"]["models"]
        self.assertEqual(project_environments(self.platform, models), {"dev": "development"})
        self.assertIsNone(models.get("infrastructure_grants"))

        self.platform["account"]["staging"] = {"aws_account_id": "444444444444"}
        self.app["environments"]["stage"] = "staging"
        self.assertEqual(project_environments(self.platform, self.datasets), {"prod": "production"})
        self.assertIn("staging", placed_accounts(self.platform, self.science))
        self.datasets["targets"] = []
        self.schema.validate(self.platform)
        self.assertEqual(project_environments(self.platform, self.datasets), {})
        with self.assertRaisesRegex(ValueError, "environments"):
            check_grant_references(self.platform, self.datasets)

    def test_placement_is_optional_and_sharing_has_one_parent(self):
        self.schema.validate(dict(self.platform, organization={"company": {}}))
        self.assertEqual(placed_accounts(self.platform, self.science), {"development", "production"})
        self.science["accounts"] = ["production"]
        check_workforce_references(self.platform)
        grants = grants_for_account(self.platform, "production", ("Workloads", "Science"))
        self.assertEqual(grants[("groups", "Science Auditors", "read_only")],
                         {("organization", "company", "Workloads", "Science")})
        with self.assertRaisesRegex(ValueError, "differs from verified"):
            grants_for_account(self.platform, "production", ("Workloads",))
        self.root["applications"] = ["analytics"]
        with self.assertRaisesRegex(ValueError, "duplicate placement"):
            check_workforce_references(self.platform)
        self.root["applications"] = ["unknown"]
        with self.assertRaisesRegex(ValueError, "unknown application"):
            check_workforce_references(self.platform)

    def test_unselected_bindings_also_obey_stage_isolation(self):
        self.app["environments"]["stage"] = "production"
        self.assertIn("333333333333", conflicting_stage_bindings(self.platform))

    def test_mixed_placement_and_incomplete_references_are_rejected(self):
        for updates in [
            {"environments": {}}, {"region": "us-west-2"}, {"targets": ["dev", "dev"]},
            {"targets": ["*"]}, {"targets": "prod"}, {"application": ""},
        ]:
            with self.subTest(updates=updates):
                entry = {**self.datasets, **updates}
                self.assertFalse(self.schema.is_valid(dict(self.platform, project={"datasets": entry})))
        for field in ("application", "targets"):
            entry = dict(self.datasets)
            del entry[field]
            self.assertFalse(self.schema.is_valid(dict(self.platform, project={"datasets": entry})))
        for updates in [{"application": "unknown"}, {"targets": ["unknown"]}]:
            with self.assertRaisesRegex(ValueError, "unknown"):
                project_environments(self.platform, {**self.datasets, **updates})
        for updates in [{"region": "us-west"}, {"region": "us-west-2\n"}, {"environments": {}}]:
            app = {**self.app, **updates}
            self.assertFalse(self.schema.is_valid(dict(self.platform, application={"research": app})))
        self.app["environments"]["dev"] = "absent"
        with self.assertRaisesRegex(ValueError, "unknown account"):
            check_workforce_references(self.platform)

    def test_metadata_is_descriptive_and_only_accepted_on_supported_owner_blocks(self):
        catalog = read_platform(EXAMPLES / "platform")
        metadata = {key: self.app[key] for key in ("display_name", "description", "homepage", "icon", "tags")}
        for kind in ("account", "project", "infrastructure", "profile", "pipeline", "site", "organization"):
            for entry in catalog[kind].values():
                entry.update(metadata)
        catalog["organization"]["company"]["ou"]["Workloads"].update(metadata)
        self.schema.validate(catalog)
        self.assertEqual(conflicting_stage_bindings(catalog), {})
        for updates in [{"display_name": " "}, {"description": []}, {"homepage": "http://example.org"},
                        {"homepage": "https://a:b@example.org"}, {"icon": False}, {"tags": {"role": 1}}]:
            with self.subTest(updates=updates):
                app = {**self.app, **updates}
                self.assertFalse(self.schema.is_valid(dict(self.platform, application={"research": app})))
        project = read_fixture(EXAMPLES / "applications/project.hcl", ["resource"])
        schema = validator("project")
        for key, value in {**metadata, "region": "us-west-2", "application": "research"}.items():
            self.assertFalse(schema.is_valid({**project, key: value}))

    def test_old_spellings_are_rejected_at_the_new_version(self):
        for name in ("onboarding", "resource_types"):
            self.assertFalse(self.schema.is_valid(dict(self.platform, registries=[name])))
        for key in ("onboarding", "resource_type"):
            self.assertFalse(self.schema.is_valid({**self.platform, key: {}}))
        grants = deepcopy(self.datasets["infrastructure_grants"])
        grants["s3-bucket"]["resource_types"] = grants["s3-bucket"].pop("infrastructure")
        self.datasets["infrastructure_grants"] = grants
        self.assertFalse(self.schema.is_valid(self.platform))
