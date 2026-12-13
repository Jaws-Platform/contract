"""Image repositories and the publish-image workload in 0.17.0."""

from copy import deepcopy
import unittest

from test_examples import EXAMPLES, read_fixture, read_platform, resolve_references, validator

FOLDER = EXAMPLES / "images"


def publish_denial(hub, request):
    """Cross-registry rules a reader applies to a publish-image job. Returns the first denial."""
    project = next(entry for app in hub["application"].values()
                   for key, entry in app["projects"].items() if key == request["project"])
    grant = project.get("infrastructure_grants", {}).get("image-repository")
    for label, resource in request.get("resource", {}).items():
        offering = hub["infrastructure"].get(resource["uses"], {})
        if offering.get("kind") != "image-repository":
            if "keep_images" in resource:
                return f"{label}: keep_images applies to image repositories only"
            continue
        if grant is None or resource["uses"] not in grant["infrastructure"]:
            return f"{label}: no image-repository grant for {resource['uses']}"
        if resource["environment"] not in grant["environments"]:
            return f"{label}: environment is not granted"
        if label not in grant.get("allowed_names", [label]):
            return f"{label}: name is not allowed"
    for label, job in request.get("job", {}).items():
        binding = project.get("jobs", {}).get(label)
        if binding is None:
            return f"{label}: job is not bound"
        if hub["pipeline"][binding["pipeline"]]["workload"] != "publish-image":
            continue
        names = job.get("inputs", {}).get("repository")
        for name in [names] if isinstance(names, str) else names or [None]:
            target = request.get("resource", {}).get(name)
            if target is None or hub["infrastructure"][target["uses"]]["kind"] != "image-repository":
                return f"{label}: repository input must name an image repository this project declares"
    return None


class ImageRepositories(unittest.TestCase):
    def setUp(self):
        self.hub = resolve_references(read_platform(FOLDER))
        self.request = read_fixture(FOLDER / "requests" / "gateway.hcl", ["resource", "job"])
        self.platform = validator("platform", version="")
        self.project = validator("project", version="")

    def test_example(self):
        self.platform.validate(self.hub)
        self.project.validate(self.request)
        self.assertIsNone(publish_denial(self.hub, self.request))

    def test_repository_templates(self):
        templates = EXAMPLES.parent / "templates"
        owner = templates / "owner" / ".jaws"
        gateway = templates / "gateway" / ".jaws"
        self.assertEqual({p.name for p in gateway.glob("*.hcl")}, {"project.hcl"})
        self.assertEqual({p.name for p in owner.glob("*.hcl")}, {"platform.hcl"})
        self.assertEqual({p.stem for p in (owner / "registries").glob("*.hcl")},
                         set(self.hub["registries"]))
        policy = resolve_references(read_platform(owner))
        request = read_fixture(gateway / "project.hcl", ["resource", "job"])
        self.assertEqual(policy, self.hub)
        self.assertEqual(request, self.request)
        self.assertIsNone(publish_denial(policy, request))

    def test_offering_shape(self):
        offering = self.hub["infrastructure"]["public-image"]
        for changes in ({"visibility": "internal"}, {"versioning": True}, {"origin": {"uses": "private-image"}},
                        {"on_removal": "delete"}, {"keep_images": 5}):
            bad = deepcopy(self.hub)
            bad["infrastructure"]["public-image"] = {**offering, **changes}
            with self.subTest(changes=changes):
                self.assertFalse(self.platform.is_valid(bad))
        bad = deepcopy(self.hub)
        del bad["infrastructure"]["public-image"]["visibility"]
        self.assertFalse(self.platform.is_valid(bad))
        # A bucket stays private.
        bad = deepcopy(self.hub)
        bad["infrastructure"]["bucket"] = {"kind": "s3-bucket", "visibility": "public", "on_removal": "retain"}
        self.assertFalse(self.platform.is_valid(bad))

    def test_grant_shape(self):
        grants = self.hub["application"]["gateway"]["projects"]["gateway"]["infrastructure_grants"]
        grant = grants["image-repository"]
        for bad_grant in ({k: v for k, v in grant.items() if k != "infrastructure"},
                          {**grant, "dependencies": {"public-image": ["private-image"]}},
                          {k: v for k, v in grant.items() if k != "max_per_project"},
                          {**grant, "registry": "example"}):
            bad = deepcopy(self.hub)
            bad["application"]["gateway"]["projects"]["gateway"]["infrastructure_grants"]["image-repository"] = bad_grant
            with self.subTest(grant=bad_grant):
                self.assertFalse(self.platform.is_valid(bad))

    def test_pipeline_shape(self):
        pipeline = self.hub["pipeline"]["image-release"]
        for changes in ({"project_inputs": []}, {"project_inputs": ["repository", "tag"]},
                        {"writes": ["anywhere"]}, {"github_environment": ""}, {"stages": [{"target": "prod"}]}):
            bad = deepcopy(self.hub)
            bad["pipeline"]["image-release"] = {**pipeline, **changes}
            with self.subTest(changes=changes):
                self.assertFalse(self.platform.is_valid(bad))
        bad = deepcopy(self.hub)
        del bad["pipeline"]["image-release"]["github_environment"]
        self.assertFalse(self.platform.is_valid(bad))
        # No other workload takes a GitHub environment.
        bad = deepcopy(self.hub)
        bad["pipeline"]["site"] = {"workload": "site-publish", "project_inputs": ["directory"], "github_environment": "publish"}
        self.assertFalse(self.platform.is_valid(bad))

    def test_project_request(self):
        for keep in (0, -1, "20", 1.5):
            bad = deepcopy(self.request)
            bad["resource"]["gateway-builds"]["keep_images"] = keep
            with self.subTest(keep=keep):
                self.assertFalse(self.project.is_valid(bad))
        cases = {
            "name is not allowed": lambda r: r["resource"].update(other=r["resource"].pop("gateway-builds")),
            "environment is not granted": lambda r: r["resource"]["gateway"].update(environment="dev"),
            "repository input must name": lambda r: r["job"]["publish"]["inputs"].update(repository="missing"),
            "job is not bound": lambda r: r["job"].update(mirror=r["job"]["publish"]),
        }
        for denial, change in cases.items():
            bad = deepcopy(self.request)
            change(bad)
            with self.subTest(denial=denial):
                self.project.validate(bad)
                self.assertIn(denial, publish_denial(self.hub, bad))
        ungranted = deepcopy(self.hub)
        ungranted["application"]["gateway"]["projects"]["gateway"]["infrastructure_grants"]["image-repository"]["infrastructure"] = ["private-image"]
        self.assertIn("no image-repository grant", publish_denial(ungranted, self.request))

    def test_earlier_version_rejects_the_new_fields(self):
        old = validator("platform", version="v0.16.0")
        self.assertFalse(old.is_valid({**self.hub, "contract_version": "0.16.0"}))


if __name__ == "__main__":
    unittest.main()
