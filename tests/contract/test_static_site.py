import unittest
from copy import deepcopy

from test_examples import EXAMPLES, read_fixture, resource_denial, validator


class ManagedStaticSite(unittest.TestCase):
    def setUp(self):
        root = EXAMPLES / "managed-static-site"
        self.owner = read_fixture(root / "platform.hcl", ["account", "site", "project", "pipeline", "infrastructure"])
        self.project = read_fixture(root / "project.hcl", ["resource", "deployment"])
        self.schema = validator("platform")

    def test_example(self):
        self.schema.validate(self.owner)
        validator("project").validate(self.project)
        offering = self.owner["infrastructure"]["public-static-site"]
        enrollment = self.owner["project"]["docs"]
        request = self.project["resource"]["web"]
        self.assertIsNone(resource_denial(self.owner, enrollment, "web", request))
        s3 = enrollment["infrastructure_grants"]["s3-bucket"]
        self.assertEqual(s3["dependencies"][request["uses"]], [offering["origin"]["uses"]])
        self.assertNotIn("infrastructure", s3)
        self.assertEqual(self.project["deployment"]["publish"], {"inputs": {"directory": "site"}})

    def test_composed_fixtures_and_old_syntax(self):
        directory = EXAMPLES / "managed-static-site"
        owner = read_fixture(directory / "composed-platform.hcl",
                             ["account", "site", "project", "pipeline", "infrastructure"])
        self.schema.validate(owner)
        s3 = owner["project"]["docs"]["infrastructure_grants"]["s3-bucket"]
        self.assertEqual(s3["infrastructure"], ["site-bucket"])
        self.assertEqual(s3["dependencies"]["public-static-site"], ["site-bucket"])
        self.assertIn("origin      = resource.content.origin",
                      (directory / "composed-project.hcl").read_text())
        project = deepcopy(self.project)
        schema = validator("project")
        note = project["resource"]["web"]
        for invalid in ("resource.content.origin", {"resource": "content", "capability": "arn"}):
            with self.subTest(origin=invalid):
                note["origin"] = invalid
                self.assertFalse(schema.is_valid(project))
        note["origin"] = {"resource": "content", "capability": "origin"}
        schema.validate(project)
        owner["infrastructure"]["public-static-site"]["origin"] = "site-bucket"
        self.assertFalse(self.schema.is_valid(owner))

    def test_invalid_kind_settings_and_private_hosting(self):
        for block, patch in [
            ("infrastructure", {"visibility": "private"}),
            ("site", {"audience": ["employees"]}),
            ("site", {"mounts": {}}),
        ]:
            with self.subTest(block=block, patch=patch):
                owner = deepcopy(self.owner)
                name = {"site": "product-docs", "infrastructure": "public-static-site"}[block]
                owner[block][name].update(patch)
                self.assertFalse(self.schema.is_valid(owner))
        del self.owner["infrastructure"]["public-static-site"]["origin"]
        self.assertFalse(self.schema.is_valid(self.owner))
