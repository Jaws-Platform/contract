"""Exercise the contract upgrade using the previous release's schemas and HCL."""

from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from test_examples import EXAMPLES, ROOT, read_fixture, read_platform, resource_denial, validator


def standalone_project(examples, project, kind):
    document = read_fixture(examples / "projects" / f"{project}.hcl", ["deployment", "job"])
    if kind == "job":
        # The released training job can run independently of its sibling deployment.
        del document["deployment"]
    return document


class UpgradeFromV040(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkout = TemporaryDirectory()
        cls.addClassCleanup(checkout.cleanup)
        previous = Path(checkout.name)
        archive = subprocess.check_output(
            ["git", "archive", "--format=zip", "v0.4.0", "examples", "schema"], cwd=ROOT
        )
        with ZipFile(BytesIO(archive)) as release:
            release.extractall(previous)
        cls.previous_examples = previous / "examples"
        cls.previous_platform = read_platform(cls.previous_examples / "platform")
        cls.current_platform = read_platform(EXAMPLES / "platform")
        cls.old_platform_schema = validator("platform", previous)
        cls.old_project_schema = validator("project", previous)
        cls.platform_schema = validator("platform")
        cls.project_schema = validator("project")

    def test_existing_platform_only_needs_version_update(self):
        self.old_platform_schema.validate(self.previous_platform)
        self.assertFalse(self.platform_schema.is_valid(self.previous_platform))
        self.platform_schema.validate(dict(self.previous_platform, contract_version="0.5.0"))

    def test_deployment_only_and_job_only_keep_their_operations(self):
        for project, kind, label in [("docs", "deployment", "publish"), ("forecast", "job", "train")]:
            with self.subTest(project=project, kind=kind):
                old = standalone_project(self.previous_examples, project, kind)
                new = standalone_project(EXAMPLES, project, kind)
                self.old_project_schema.validate(old)
                self.assertFalse(self.project_schema.is_valid(old))
                self.project_schema.validate(new)
                self.assertEqual(new, dict(old, contract_version="0.5.0"))
                pipeline = new[kind][label]["uses"]
                enrollment = self.current_platform["onboarding"][project]
                self.assertEqual(enrollment, self.previous_platform["onboarding"][project])
                self.assertIn(pipeline, enrollment["pipelines"])
                self.assertEqual(self.current_platform["pipeline"][pipeline],
                                 self.previous_platform["pipeline"][pipeline])

    def test_existing_enrollments_gain_no_bucket_rights(self):
        resource = {"uses": "private-bucket", "environment": "dev"}
        for project in self.previous_platform["onboarding"]:
            with self.subTest(project=project):
                enrollment = self.current_platform["onboarding"][project]
                self.assertNotIn("resource_grants", enrollment)
                self.assertEqual(resource_denial(self.current_platform, enrollment, "results", resource),
                                 "resource_grants")

    def test_old_reader_rejects_new_restriction_even_at_old_version(self):
        # Keep the old version and all other old fields to isolate the unsupported rule.
        enrollment = dict(self.previous_platform["onboarding"]["forecast"])
        enrollment["resource_grants"] = self.current_platform["onboarding"]["reports"]["resource_grants"]
        hub = dict(self.previous_platform, onboarding={"forecast": enrollment})
        errors = list(self.old_platform_schema.iter_errors(hub))
        self.assertEqual(len(errors), 1)
        self.assertEqual(list(errors[0].path), ["onboarding", "forecast"])
        self.assertEqual(errors[0].validator, "additionalProperties")
        self.assertIn("resource_grants", errors[0].message)
