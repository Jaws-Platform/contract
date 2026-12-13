"""GPU authoring contract. Runtime authorization is never inferred from schema validity."""
import unittest
from copy import deepcopy

from test_examples import EXAMPLES, read_fixture, read_platform, resolve_references, validator


class GpuJobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner = validator("platform", version="")
        cls.hub = resolve_references(read_platform(EXAMPLES / "gpu"))

    def test_grants(self):
        self.owner.validate(self.hub)
        project = read_fixture(EXAMPLES / "gpu/project.hcl", ["job"])
        validator("project", version="").validate(project)
        grant = self.hub["application"]["board-lab"]["projects"][project["project"]]
        for job, op in project["job"].items():
            pipeline = self.hub["pipeline"][grant["jobs"][job]["pipeline"]]
            self.assertEqual(set(op["inputs"]), set(pipeline["project_inputs"]))
            self.assertFalse(set(op["inputs"]).intersection(pipeline["submission_inputs"]))

    def test_reject_mixed_authority(self):
        for kind, name, patch in [
            ("profile", "single-regular", {"max_retries": 0}),
            ("profile", "single-regular", {"recovery": "automatic-on-capacity-loss"}),
            ("profile", "single-spot", {"max_retries": -1}),
            ("profile", "single-spot", {"max_gpu_seconds": 0}),
            ("profile", "single-spot", {"recovery": "review"}),
            ("pipeline", "rook-fit", {"resume": "restart"}),
            ("pipeline", "rook-fit", {"allowed_profiles": []}),
            ("pipeline", "rook-fit", {"project_inputs": ["entrypoint", "dataset", "profile"]}),
            ("pipeline", "rook-fit", {"optional_submission_inputs": ["max_retries"]}),
            ("pipeline", "rook-restore", {"submission_inputs": ["image_digest", "profile"]}),
            ("pipeline", "rook-restore", {"max_wall_seconds": 0}),
            ("pipeline", "rook-restore", {"reads": ["games/audited"]}),
        ]:
            with self.subTest(name=name, patch=patch):
                hub = deepcopy(self.hub)
                hub[kind][name].update(patch)
                self.assertFalse(self.owner.is_valid(hub))
        hub = deepcopy(self.hub)
        del hub["profile"]["single-spot"]["max_retries"]
        self.assertFalse(self.owner.is_valid(hub))

    def test_protected_approval_fields(self):
        for patch in [{"gpu_approval_window": "0m"}, {"training_approvers": {}},
                      {"manual_recovery_approvers": {"groups": ["*"]}}, {"max_concurrent_gpu_jobs": 0}]:
            with self.subTest(patch=patch):
                hub = deepcopy(self.hub)
                hub["application"]["board-lab"]["projects"]["rook"].update(patch)
                self.assertFalse(self.owner.is_valid(hub))
