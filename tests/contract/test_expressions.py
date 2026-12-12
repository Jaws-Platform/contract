"""Check the expression fixtures. A reader evaluates the HCL; this suite checks the declared result."""

import json
import unittest

from test_examples import (EXAMPLES, REGISTRIES, account_environment_mismatches, check_grant_references,
                           check_operation_grants, conflicting_stage_bindings, validator)

FIXTURE = EXAMPLES / "expressions"


class ExpressionFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected = json.loads((FIXTURE / "expected.json").read_text())
        cls.denials = json.loads((FIXTURE / "rejected" / "errors.json").read_text())

    def test_expected_declaration_passes_the_schema_and_registry_checks(self):
        hub = self.expected
        validator("platform").validate(hub)
        self.assertIn(hub["tooling_account"], hub["account"])
        self.assertEqual(conflicting_stage_bindings(hub), {})
        self.assertEqual(account_environment_mismatches(hub), {})
        check_operation_grants(hub)
        for registration in hub["project"].values():
            if "site" in registration:
                self.assertIn(registration["site"], hub["site"])
            check_grant_references(hub, registration)

    def test_expected_declaration_holds_values_only(self):
        """Nothing a reader must evaluate, and no reader-only block, survives normalization."""
        self.assertNotIn("locals", self.expected)
        self.assertNotIn("dynamic", self.expected)
        self.assertNotIn("dynamic", self.expected["account"]["production"])
        raw = (FIXTURE / "expected.json").read_text()
        for marker in ("${", "%{", "local.", "null"):
            self.assertNotIn(marker, raw)
        self.assertEqual(raw, json.dumps(self.expected, indent=2, sort_keys=True) + "\n")

    def test_each_listed_registry_has_a_source_and_only_its_blocks(self):
        files = {path.stem for path in (FIXTURE / "registries").glob("*.hcl")}
        self.assertEqual(files, set(self.expected["registries"]))
        kinds = {kind for name in files for kind in REGISTRIES[name]}
        self.assertEqual(self.expected.keys() - {"contract_version", "tooling_account", "registries"}, kinds)

    def test_sources_use_each_supported_construct(self):
        source = "".join(path.read_text() for path in sorted(FIXTURE.rglob("*.hcl"))
                         if path.parent.name != "rejected")
        for construct in ("locals {", "local.", "${", "%{if", "[for ", " if ", " ? ", "[*]", " * ", "null",
                          'dynamic "account"', 'dynamic "access"', "iterator = "):
            self.assertIn(construct, source)

    def test_every_rejected_file_declares_its_denial(self):
        files = {path.name for path in (FIXTURE / "rejected").glob("*.hcl")}
        self.assertEqual(files, self.denials.keys())
        for name, denial in self.denials.items():
            with self.subTest(name=name):
                self.assertIn(denial["declaration"], ("platform", "project"))
                self.assertTrue(denial["error"])


if __name__ == "__main__":
    unittest.main()
