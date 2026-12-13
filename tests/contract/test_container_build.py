"""Image build inputs of the container-service workload in 0.18.0."""

from copy import deepcopy
import unittest

from test_examples import EXAMPLES, read_platform, resolve_references, validator


class ContainerBuildInputs(unittest.TestCase):
    def setUp(self):
        self.hub = resolve_references(read_platform(EXAMPLES / "shared"))
        self.platform = validator("platform", version="")

    def test_example_delegates_the_build(self):
        self.platform.validate(self.hub)
        inputs = self.hub["pipeline"]["service-release"]["project_inputs"]
        self.assertEqual(inputs, ["dockerfile", "smoke_test", "acceptance_test"])

    def test_only_known_inputs(self):
        for inputs in (["build_args"], ["dockerfile", "context"], ["directory"]):
            bad = deepcopy(self.hub)
            bad["pipeline"]["service-release"]["project_inputs"] = inputs
            with self.subTest(inputs=inputs):
                self.assertFalse(self.platform.is_valid(bad))

    def test_build_inputs_are_container_service_only(self):
        bad = deepcopy(self.hub)
        bad["pipeline"]["site"] = {"workload": "site-publish", "project_inputs": ["dockerfile"]}
        self.assertFalse(self.platform.is_valid(bad))

    def test_earlier_version_rejects_the_new_inputs(self):
        old = validator("platform", version="v0.17.0")
        self.assertFalse(old.is_valid({**self.hub, "contract_version": "0.17.0"}))
        legacy = deepcopy(self.hub)
        for pipe in legacy["pipeline"].values():
            pipe["project_inputs"] = [i for i in pipe["project_inputs"] if i not in ("dockerfile", "smoke_test")]
        self.assertTrue(old.is_valid({**legacy, "contract_version": "0.17.0"}))


if __name__ == "__main__":
    unittest.main()
