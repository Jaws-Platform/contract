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
        self.assertIsNone(resource_denial(self.owner, enrollment, "web",
                                           dict(request, uses=offering["origin"])))
        self.assertEqual(self.project["deployment"]["publish"], {"inputs": {"directory": "site"}})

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
