"""Offline contact conformance with fictional records and preverified account placement."""

from copy import deepcopy
import unittest

from test_examples import EXAMPLES, read_fixture, read_platform, validator
from test_workforce import org_scopes

ALTERNATES = ("billing", "security", "operations")
ROLES = ("primary", *ALTERNATES)


def contact_choices(node):
    """Flatten only explicit choices, keeping each whole record together."""
    choices = {}
    if isinstance(node.get("contacts"), dict):
        choices.update(node["contacts"])
    if "primary_contact" in node:
        choices["primary"] = node["primary_contact"]
    return choices


def contact_record(hub, role, choice):
    if isinstance(choice, dict):
        return choice
    kind = "primary_contact" if role == "primary" else "alternate_contact"
    try:
        return hub.get(kind, {})[choice]
    except KeyError:
        raise ValueError(f"{role}: unknown {kind} label {choice}") from None


def check_contact_references(hub):
    scopes = list(hub.get("account", {}).values())
    for org in hub.get("organization", {}).values():
        scopes.extend(node for _, node in org_scopes(org))
    for node in scopes:
        for role, choice in contact_choices(node).items():
            contact_record(hub, role, choice)


def selected_contacts(hub, alias, verified_ou_path, *, management=False):
    """Project a verified organization member or management account, without AWS calls."""
    account = hub["account"][alias]
    selected = {}
    for org_label, root in hub.get("organization", {}).items():
        for path, node in org_scopes(root):
            if alias in node.get("accounts", []) and path != verified_ou_path:
                raise ValueError("declared placement differs from verified placement")
            if management:
                use_scope = not path and account.get("contacts") == "inherit"
            else:
                use_scope = verified_ou_path[:len(path)] == path
            if use_scope:
                for role, choice in contact_choices(node).items():
                    selected[role] = (("organization", org_label, *path), choice)
    for role, choice in contact_choices(account).items():
        selected[role] = (("account", alias), choice)
    unmanaged = ROLES if account.get("contacts") == "unmanaged" else account.get("unmanaged_contacts", ())
    return {role: (source, contact_record(hub, role, choice))
            for role, (source, choice) in selected.items() if role not in unmanaged}


class AccountContacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platform = read_platform(EXAMPLES / "platform")
        cls.schema = validator("platform")

    def setUp(self):
        self.hub = deepcopy(self.platform)

    def test_member_inherits_each_role_from_nearest_scope(self):
        self.schema.validate(self.hub)
        check_contact_references(self.hub)
        path = ("Workloads", "Research")
        org = ("organization", "company")
        expected = {
            "primary": ((*org, "Workloads"), self.hub["primary_contact"]["field-office"]),
            "billing": (org, self.hub["alternate_contact"]["finance"]),
            "security": (org, self.hub["alternate_contact"]["security-desk"]),
            "operations": ((*org, *path), self.hub["alternate_contact"]["research-ops"]),
        }
        self.assertEqual(selected_contacts(self.hub, "development", path), expected)
        self.assertEqual(selected_contacts(self.hub, "staging", path), expected)
        with self.assertRaisesRegex(ValueError, "differs from verified placement"):
            selected_contacts(self.hub, "development", ("Other", "Research"))

    def test_complete_overrides_replace_whole_records_and_removal_reveals_defaults(self):
        alias = "production"
        account = self.hub["account"][alias]
        selected = selected_contacts(self.hub, alias, ())
        scope = ("account", alias)
        self.assertEqual(selected["primary"], (scope, self.hub["primary_contact"]["field-office"]))
        self.assertNotIn("line2", selected["primary"][1]["address"])
        self.assertNotIn("company_name", selected["primary"][1])
        self.assertEqual(selected["billing"], (scope, account["contacts"]["billing"]))
        self.assertEqual(selected["security"][0], ("organization", "company"))
        self.assertNotIn("operations", selected)

        # Exercise the other form for each kind as well.
        account["primary_contact"] = deepcopy(self.hub["primary_contact"]["field-office"])
        account["contacts"]["billing"] = "security-desk"
        self.schema.validate(self.hub)
        selected = selected_contacts(self.hub, alias, ())
        self.assertEqual(selected["primary"], (scope, account["primary_contact"]))
        self.assertEqual(selected["billing"], (scope, self.hub["alternate_contact"]["security-desk"]))

        for field in ("primary_contact", "contacts", "unmanaged_contacts"):
            del account[field]
        org = ("organization", "company")
        self.assertEqual(selected_contacts(self.hub, alias, ()), {
            "primary": (org, self.hub["primary_contact"]["head-office"]),
            "billing": (org, self.hub["alternate_contact"]["finance"]),
            "security": (org, self.hub["alternate_contact"]["security-desk"]),
            "operations": (org, self.hub["alternate_contact"]["platform-ops"]),
        })

    def test_management_requires_explicit_opt_in_to_organization_defaults(self):
        alias = "management"
        account = self.hub["account"][alias]
        selected = selected_contacts(self.hub, alias, (), management=True)
        self.assertEqual(set(selected), set(ROLES))
        self.assertEqual({source for source, _ in selected.values()}, {("organization", "company")})
        del account["contacts"]
        self.assertEqual(selected_contacts(self.hub, alias, (), management=True), {})
        account["contacts"] = {"billing": "finance"}
        self.schema.validate(self.hub)
        self.assertEqual(set(selected_contacts(self.hub, alias, (), management=True)), {"billing"})

    def test_unmanaged_roles_have_no_desired_aws_value(self):
        path = ("Workloads", "Research")
        alias = "development"
        account = self.hub["account"][alias]
        previously_owned = selected_contacts(self.hub, alias, path)
        self.assertEqual(set(previously_owned), set(ROLES))

        # An owned role missing from the desired set is eligible for ownership release only.
        for opted_out in ROLES:
            with self.subTest(role=opted_out):
                account["unmanaged_contacts"] = [opted_out]
                self.schema.validate(self.hub)
                desired = selected_contacts(self.hub, alias, path)
                self.assertEqual(desired, {role: selection for role, selection in previously_owned.items()
                                           if role != opted_out})

        del account["unmanaged_contacts"]
        account["contacts"] = "unmanaged"
        self.schema.validate(self.hub)
        self.assertEqual(selected_contacts(self.hub, alias, path), {})

        del account["contacts"]
        for _, level in org_scopes(self.hub["organization"]["company"]):
            level.pop("contacts", None)
            level.pop("primary_contact", None)
        self.assertEqual(selected_contacts(self.hub, alias, path), {})

    def test_invalid_account_combinations_and_incomplete_records(self):
        invalid = [
            {"contacts": "unmanaged", "primary_contact": "field-office"},
            {"contacts": "unmanaged", "unmanaged_contacts": []},
            {"primary_contact": "field-office", "unmanaged_contacts": ["primary"]},
            *({"contacts": {role: "finance"}, "unmanaged_contacts": [role]} for role in ALTERNATES),
            {"contacts": {"primary": "field-office"}},
            {"contacts": {"billing": {"email": "finance@example.org"}}},
            {"contacts": {"billing": "finance", "other": "finance"}},
            {"contacts": "other"},
            {"unmanaged_contacts": ["billing", "billing"]},
            {"unmanaged_contacts": ["other"]},
            {"primary_contact": {"full_name": "Taylor Example"}},
        ]
        primary = deepcopy(self.hub["primary_contact"]["field-office"])
        for field in ("state_or_region", "line1", "city", "postal_code", "country_code"):
            patch = deepcopy(primary)
            del patch["address"][field]
            invalid.append({"primary_contact": patch})
        for settings in invalid:
            with self.subTest(settings=settings):
                self.hub["account"]["production"] = {"aws_account_id": "333333333333", **settings}
                self.assertFalse(self.schema.is_valid(self.hub))

    def test_unknown_labels_and_wrong_registry_kind_are_rejected(self):
        org = self.hub["organization"]["company"]
        for role, label in (("primary", "finance"), ("billing", "head-office"), ("security", "unknown")):
            with self.subTest(role=role):
                candidate = deepcopy(self.hub)
                root = candidate["organization"]["company"]
                if role == "primary":
                    root["primary_contact"] = label
                else:
                    root["contacts"][role] = label
                self.schema.validate(candidate)
                with self.assertRaisesRegex(ValueError, f"{role}: unknown"):
                    check_contact_references(candidate)
        for invalid in ("unmanaged", "inherit", {"billing": self.hub["alternate_contact"]["finance"]}):
            with self.subTest(scope_contacts=invalid):
                org["contacts"] = invalid
                self.assertFalse(self.schema.is_valid(self.hub))

    def test_project_cannot_declare_account_contacts(self):
        denied = read_fixture(EXAMPLES / "rejected" / "account-contacts.hcl", ["account"])
        project_schema = validator("project")
        errors = list(project_schema.iter_errors(denied))
        self.assertEqual([error.validator for error in errors], ["additionalProperties"])
        self.assertIn("'account'", errors[0].message)
        del denied["account"]
        project_schema.validate(denied)
        for field in ("organization", "primary_contact", "alternate_contact", "contacts", "unmanaged_contacts"):
            with self.subTest(field=field):
                self.assertFalse(project_schema.is_valid(dict(denied, **{field: {}})))
