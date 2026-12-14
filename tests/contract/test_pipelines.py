"""Service pipelines: the owner's template, the project's instance, and the shared fit cases."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from test_examples import EXAMPLES, read_fixture, read_platform, resolve_references, validator

PIPE = "service-release"


class ServicePipelines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hubs = {name: resolve_references(read_platform(EXAMPLES / name)) for name in ("shared", "custom")}
        cls.platform = validator("platform", version="")
        cls.project = validator("project", version="")

    def accepts(self, change, pipe=PIPE):
        """Apply a change to one template of the shared platform and validate it."""
        hub = deepcopy(self.hubs["shared"])
        change(hub["pipeline"][pipe])
        return self.platform.is_valid(hub)

    def deploys(self, body, kind="deployment"):
        return self.project.is_valid({"contract_version": "0.22.0", "project": "catalog-api", kind: {"release": body}})

    def test_worked_examples_keep_their_order(self):
        for hub, pipe, order in (("shared", PIPE, ["dev", "prod"]),
                                 ("custom", "atlas-release", ["omega", "alpha", "beta", "gamma", "zeta"])):
            with self.subTest(hub):
                self.platform.validate(self.hubs[hub])
                self.assertEqual([stage["name"] for stage in self.hubs[hub]["pipeline"][pipe]["stage"]], order)

    def test_template_forms(self):
        cases = {
            "healthy_for": ((("stage", 1),), ["5m", {"min": "5m", "max": "30m"}, {"one_of": ["5m", "10m"]}],
                            [{"min": "5m"}, {"any": True}, {"min": "5m", "max": "9m", "one_of": ["5m"]}, {"one_of": []},
                             5, "0m", "5d", "9999999m", {}]),
            "dockerfile": ((("build",),), ["Dockerfile", "docker/app/Dockerfile", ".jaws/Dockerfile", {"any": True},
                                           {"one_of": ["Dockerfile"]}],
                           [{"any": False}, "../Dockerfile", "a/../Dockerfile", "/Dockerfile", "-f", "a//b", "a/", ".", "",
                            {"min": "5m", "max": "9m"}]),
            "approval": ((("stage", 1),), ["platform-owner", {"one_of": ["platform-owner", "release-manager"]}],
                         [{"any": True}, {"one_of": ["a", "a"]}, "not a name", ""]),
        }
        for field, ((path,), valid, invalid) in cases.items():
            for expected, values in ((True, valid), (False, invalid)):
                for value in values:
                    def change(pipe):
                        for key in path:
                            pipe = pipe[key]
                        pipe[field] = value
                    with self.subTest(field=field, value=value):
                        self.assertEqual(self.accepts(change), expected)

    def test_check_is_for_the_first_stage(self):
        self.assertFalse(self.accepts(lambda pipe: pipe["stage"][1].update(check="image")))
        self.assertFalse(self.accepts(lambda pipe: pipe["stage"][0].update(check="script")))

    def test_a_pipeline_needs_a_stage_but_not_a_build(self):
        self.assertTrue(self.accepts(lambda pipe: pipe.pop("build")))
        self.assertFalse(self.accepts(lambda pipe: pipe.pop("stage")))
        self.assertFalse(self.accepts(lambda pipe: pipe.update(stage=[])))
        self.assertFalse(self.accepts(lambda pipe: pipe["build"].pop("check")))

    def test_old_service_grammar_is_gone(self):
        for old in ({"project_inputs": ["dockerfile"]}, {"project_inputs": []}, {"stages": [{"target": "dev"}]}):
            with self.subTest(old):
                self.assertFalse(self.accepts(lambda pipe: pipe.update(old)))
        for old in ({"target": "dev"}, {"before_deploy": [{"approval": "platform-owner"}]},
                    {"after_deploy": [{"healthy_for": "5m"}]}):
            with self.subTest(old):
                self.assertFalse(self.accepts(lambda pipe: pipe["stage"][0].update(old)))

    def test_other_workloads_still_need_project_inputs(self):
        hub = deepcopy(self.hubs["shared"])

        def site(**fields):
            hub["pipeline"]["site"] = {"workload": "site-publish", **fields}
            return self.platform.is_valid(hub)

        self.assertTrue(site(project_inputs=["directory"]))
        self.assertFalse(site())
        self.assertFalse(site(project_inputs=["dockerfile"]))
        self.assertFalse(site(project_inputs=["directory"], stage=[{"name": "dev"}]))
        self.assertFalse(site(project_inputs=["directory"], build={"dockerfile": "Dockerfile", "check": "image"}))

    def test_deployment_is_inputs_or_a_pipeline(self):
        stage = [{"name": "dev"}]
        for body in ({}, {"inputs": {"directory": "site"}}, {"pipeline": PIPE, "stage": stage}):
            with self.subTest(valid=body):
                self.assertTrue(self.deploys(body))
        for body in ({"inputs": {}, "pipeline": PIPE, "stage": stage}, {"pipeline": PIPE}, {"stage": stage},
                     {"pipeline": PIPE, "stage": []}, {"pipeline": PIPE, "stage": stage, "service": "catalog-api"}):
            with self.subTest(invalid=body):
                self.assertFalse(self.deploys(body))
        self.assertTrue(self.deploys({"inputs": {"directory": "site"}}, kind="job"))
        self.assertFalse(self.deploys({"pipeline": PIPE, "stage": stage}, kind="job"))

    def test_project_values_are_plain(self):
        def prod(**steps):
            return self.deploys({"pipeline": PIPE, "stage": [{"name": "prod", **steps}]})

        self.assertTrue(prod(healthy_for="5m", approval="platform-owner"))
        for steps in ({"healthy_for": {"min": "5m", "max": "30m"}}, {"healthy_for": {"one_of": ["5m"]}},
                      {"approval": {"one_of": ["platform-owner"]}}, {"bake": "5m"}):
            with self.subTest(steps):
                self.assertFalse(prod(**steps))

    def test_shared_cases(self):
        # The schema alone already refuses these projects. The other mismatches need both files.
        malformed = {"not a duration", "too long to count", "missing dockerfile", "dockerfile outside"}
        cases = json.loads((EXAMPLES / "pipelines" / "cases.json").read_text())
        self.assertLessEqual(malformed, {case["name"] for case in cases})
        for case in cases:
            with self.subTest(case["name"]):
                def replace(pipe):
                    pipe.clear()
                    pipe.update(case["template"], workload="container-service")
                self.assertTrue(self.accepts(replace))
                self.assertEqual(self.deploys(case["project"]), case["name"] not in malformed)
                self.assertNotEqual(bool(case["problems"]), bool(case["digest"]))

    def test_published_template_is_the_owners(self):
        path = EXAMPLES / "shared" / "requests" / "catalog-api.pipeline.hcl"
        copy = read_fixture(path, ["pipeline"], typed=True)
        self.assertEqual(copy, {"contract_version": self.hubs["shared"]["contract_version"],
                                "pipeline": {PIPE: self.hubs["shared"]["pipeline"][PIPE]}})

    def test_approvers_are_declared(self):
        for name, hub in self.hubs.items():
            for pipe in hub["pipeline"].values():
                for stage in pipe["stage"]:
                    if "approval" in stage:
                        with self.subTest(name):
                            self.assertIn(stage["approval"], hub["approver"])
        key = self.hubs["shared"]["approver"]["platform-owner"]["public_key"]
        for approver in ({"public_key": "ed25519:AAEC"}, {"public_key": key.replace("Hh8=", "Hh9=")}, {"public_key": key.removeprefix("ed25519:")}, {},
                         {"public_key": key, "private_key": key}):
            with self.subTest(approver):
                self.assertFalse(self.platform.is_valid(dict(self.hubs["shared"], approver={"platform-owner": approver})))

    def test_reader_refuses_repeated_blocks(self):
        for text in ('build {\n}\nbuild {\n}', 'stage "dev" {\n}\nstage "dev" {\n}'):
            with self.subTest(text), self.assertRaisesRegex(ValueError, "duplicate"):
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "project.hcl"
                    path.write_text(f'deployment "release" {{\n{text}\n}}\n')
                    read_fixture(path, ["deployment"])


if __name__ == "__main__":
    unittest.main()
