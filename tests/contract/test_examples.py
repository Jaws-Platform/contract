"""Check the public fixtures. Runtime authorization belongs to each executor."""

import json
from pathlib import Path
import unittest

import hcl2
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
REGISTRIES = {
    "accounts": "account", "pipelines": "pipeline", "profiles": "profile",
    "sites": "site", "onboarding": "onboarding",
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


def validator(kind):
    schema = json.loads((ROOT / "schema" / f"{kind}.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


class PublicExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = EXAMPLES / "platform"
        cls.platform = read_fixture(folder / "platform.hcl", REGISTRIES.values())
        for name in cls.platform["registries"]:
            kind = REGISTRIES[name]
            fragment = read_fixture(folder / "registries" / f"{name}.hcl", [kind])
            if set(fragment) != {kind} or kind in cls.platform:
                raise ValueError(f"Expected a single source of {kind} blocks in {name}.hcl")
            cls.platform.update(fragment)
        cls.platform_schema = validator("platform")
        cls.project_schema = validator("project")

    def test_platform_and_registry_references(self):
        hub = self.platform
        self.platform_schema.validate(hub)
        self.assertIn(hub["tooling_account"], hub["account"])
        for registration in hub["onboarding"].values():
            self.assertLessEqual(set(registration["pipelines"]), hub["pipeline"].keys())
            if "site" in registration:
                self.assertIn(registration["site"], hub["site"])
            accounts = registration.get("environments", {}).values()
            self.assertLessEqual(set(accounts), hub["account"].keys())
        for pipeline in hub["pipeline"].values():
            self.assertLessEqual(set(pipeline.get("allowed_profiles", [])), hub["profile"].keys())

    def test_onboarded_projects_match_their_pipelines(self):
        projects = sorted((EXAMPLES / "projects").glob("*.hcl"))
        self.assertEqual({path.stem for path in projects}, self.platform["onboarding"].keys())
        for path in projects:
            with self.subTest(project=path.stem):
                project = read_fixture(path, ["deployment", "job"])
                self.project_schema.validate(project)
                self.assertEqual(project["project"], path.stem)
                entry = self.platform["onboarding"][path.stem]
                for kind in ("deployment", "job"):
                    for op in project.get(kind, {}).values():
                        self.assertIn(op["uses"], entry["pipelines"])
                        pipeline = self.platform["pipeline"][op["uses"]]
                        self.assertEqual(set(op["inputs"]), set(pipeline["project_inputs"]))
                        if "profile" in op["inputs"]:
                            self.assertIn(op["inputs"]["profile"], pipeline["allowed_profiles"])

    def test_repository_url(self):
        def accepts(repository, **fields):
            return self.platform_schema.is_valid({
                "contract_version": self.platform["contract_version"],
                "onboarding": {"docs": {"repository": repository, "pipelines": [], **fields}},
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
        self.assertIn(operation["uses"], entry["pipelines"])
        self.assertNotEqual(operation["inputs"]["site"], entry["site"])
        pipeline = self.platform["pipeline"][operation["uses"]]
        self.assertEqual(operation["inputs"].keys() - set(pipeline["project_inputs"]), {"site"})
