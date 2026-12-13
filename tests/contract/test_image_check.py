"""The image check of the container-service workload in 0.19.0."""

from copy import deepcopy
import hashlib
import json
import unittest

from test_examples import EXAMPLES, read_platform, resolve_references, validator

PIPE = "service-release"


def parse_label(raw):
    """Apply the label grammar in docs/image-check.md. Raise ValueError when malformed."""
    if len(raw.encode()) > 512:
        raise ValueError("longer than 512 bytes")
    argv = json.loads(raw)
    if type(argv) is not list or not 1 <= len(argv) <= 16:
        raise ValueError("expected an array of 1 to 16 strings")
    for arg in argv:
        if type(arg) is not str or not arg or any(not 0x20 <= ord(c) <= 0x7E for c in arg):
            raise ValueError("expected nonempty strings of printable ASCII")
    return argv


class ImageCheck(unittest.TestCase):
    def setUp(self):
        self.hub = resolve_references(read_platform(EXAMPLES / "shared"))
        self.platform = validator("platform", version="")

    def changed(self, stages=None, inputs=None):
        hub = deepcopy(self.hub)
        pipe = hub["pipeline"][PIPE]
        if stages is not None:
            pipe["stages"] = stages
        if inputs is not None:
            pipe["project_inputs"] = inputs
        return hub

    def test_example_checks_the_first_stage(self):
        self.platform.validate(self.hub)
        pipe = self.hub["pipeline"][PIPE]
        self.assertEqual(pipe["project_inputs"], ["dockerfile"])
        self.assertEqual(pipe["stages"][0]["after_deploy"], [{"test": "image.check"}])
        self.assertEqual(self.hub["pipeline"]["development-only"]["project_inputs"], [])

    def test_gate_is_legal_only_after_the_first_deploy(self):
        check = [{"test": "image.check"}]
        self.assertFalse(self.platform.is_valid(self.changed([{"target": "dev", "before_deploy": check}])))
        self.assertFalse(self.platform.is_valid(self.changed([{"target": "dev"}, {"target": "prod", "after_deploy": check}])))
        self.assertFalse(self.platform.is_valid(self.changed([{"target": "dev"}, {"target": "prod", "before_deploy": check}])))
        self.assertTrue(self.platform.is_valid(self.changed(
            [{"target": "dev", "after_deploy": [{"healthy_for": "5m"}, *check]}, {"target": "prod", "after_deploy": [{"healthy_for": "5m"}]}])))

    def test_project_scripts_are_gone(self):
        for inputs in (["smoke_test"], ["acceptance_test"], ["dockerfile", "context"]):
            with self.subTest(inputs=inputs):
                self.assertFalse(self.platform.is_valid(self.changed(inputs=inputs)))
        self.assertFalse(self.platform.is_valid(self.changed([{"target": "dev", "after_deploy": [{"test": "project.acceptance_test"}]}])))

    def test_dockerfile_is_container_service_only(self):
        bad = deepcopy(self.hub)
        bad["pipeline"]["site"] = {"workload": "site-publish", "project_inputs": ["dockerfile"]}
        self.assertFalse(self.platform.is_valid(bad))

    def test_label_vectors(self):
        vectors = json.loads((EXAMPLES / "image-check" / "labels.json").read_text())
        for case in vectors["accept"]:
            with self.subTest(accept=case["name"]):
                self.assertEqual(parse_label(case["label"]), case["argv"])
                digest = hashlib.sha256(case["label"].encode()).hexdigest()
                self.assertEqual(case["argv_sha256"], "sha256:" + digest)
        for case in vectors["reject"]:
            with self.subTest(reject=case["name"]), self.assertRaises(ValueError):
                parse_label(case["label"])


if __name__ == "__main__":
    unittest.main()
