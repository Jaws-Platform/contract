"""Conformance examples for owner-authored placements, account grants and native group rosters."""

from copy import deepcopy
import unittest

import hcl2

from test_examples import EXAMPLES, HCL_VALUE_OPTIONS, normalize_blocks, read_fixture, read_platform, validator


def org_scopes(node, path=()):
    yield path, node
    for label, child in node.get("ou", {}).items():
        yield from org_scopes(child, (*path, label))


def placed_accounts(platform, node):
    aliases = set(node.get("accounts", []))
    for name in node.get("applications", []):
        if name not in platform.get("application", {}):
            raise ValueError(f"unknown application {name}")
        aliases.update(platform["application"][name]["environments"].values())
    return aliases


def check_workforce_references(platform):
    """Check the bindings that can be resolved entirely within the protected platform."""
    accounts = platform.get("account", {})
    placements = {}
    for root in platform.get("organization", {}).values():
        for path, node in org_scopes(root):
            for alias in placed_accounts(platform, node):
                if alias not in accounts:
                    raise ValueError(f"unknown account {alias}")
                account_id = accounts[alias]["aws_account_id"]
                if account_id in placements:
                    raise ValueError(f"duplicate placement of {account_id}")
                placements[account_id] = path
    names = [group["display_name"] for group in platform.get("managed_group", {}).values()]
    if len(names) != len(set(names)):
        raise ValueError("multiple managed groups claim the same display name")


def grants_for_account(platform, alias, verified_ou_path):
    """Example projection for one already verified, registered active member account."""
    levels = []
    for org_label, root in platform.get("organization", {}).items():
        for path, node in org_scopes(root):
            if alias in placed_accounts(platform, node) and path != verified_ou_path:
                raise ValueError(f"{alias}: declared placement differs from verified placement")
            if verified_ou_path[:len(path)] == path:
                levels.append((("organization", org_label, *path), node))
    levels.append((("account", alias), platform["account"][alias]))
    grants = {}
    for source, node in levels:
        for permission, recipients in node.get("access", {}).items():
            for kind, names in recipients.items():
                for name in names:
                    grants.setdefault((kind, name, permission), set()).add(source)
    return grants


def permissions_for_user(grants, username, managed_groups):
    """Join the example's account assignments to its known native group memberships."""
    memberships = {group["display_name"] for group in managed_groups.values()
                   if username in group["members"]}
    return {role for kind, name, role in grants
            if (kind == "users" and name == username) or (kind == "groups" and name in memberships)}


class WorkforceAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platform = read_platform(EXAMPLES / "platform")
        cls.schema = validator("platform")

    def test_checked_example_explains_direct_and_inherited_grants(self):
        self.schema.validate(self.platform)
        check_workforce_references(self.platform)
        company = ("organization", "company")
        research = ("Workloads", "Research")
        audit = ("groups", "Cloud Auditors", "read_only")
        operators = ("groups", "Research Operators", "administrator")
        reviewer = ("users", "reviewer@example.org", "read_only")
        self.assertEqual(grants_for_account(self.platform, "development", research),
                         {audit: {company}, operators: {(*company, *research)}})
        self.assertEqual(grants_for_account(self.platform, "production", ()),
                         {audit: {company}, reviewer: {("account", "production")}})
        # This registered account has no declared placement. Use the full observed path.
        self.assertIn(operators, grants_for_account(self.platform, "tooling", (*research, "Labs")))
        self.assertNotIn(operators, grants_for_account(self.platform, "tooling", ("Other", "Research")))
        with self.assertRaisesRegex(ValueError, "differs from verified placement"):
            grants_for_account(self.platform, "development", ("Other", "Research"))

    def test_roster_change_changes_people_reached_by_an_existing_group_assignment(self):
        hub = deepcopy(self.platform)
        paths = {"development": ("Workloads", "Research"), "staging": ("Workloads", "Research"),
                 "production": ()}
        assignments = {alias: grants_for_account(hub, alias, path) for alias, path in paths.items()}
        reviewer = "reviewer@example.org"
        rosters = hub["managed_group"]

        def permissions():
            return {alias: permissions_for_user(grants, reviewer, rosters)
                    for alias, grants in assignments.items()}

        original = {"development": set(), "staging": set(), "production": {"read_only"}}
        self.assertEqual(permissions(), original)
        rosters["research"]["members"].append(reviewer)
        self.schema.validate(hub)
        self.assertEqual(permissions(), {"development": {"administrator"}, "staging": {"administrator"},
                                         "production": {"read_only"}})
        self.assertEqual(assignments, {alias: grants_for_account(hub, alias, path) for alias, path in paths.items()})
        rosters["research"]["members"].remove(reviewer)
        self.assertEqual(permissions(), original)

    def test_overlapping_grants_keep_both_sources(self):
        hub = deepcopy(self.platform)
        key = ("groups", "Cloud Auditors", "read_only")
        hub["account"]["development"]["access"] = {"read_only": {"groups": ["Cloud Auditors"]}}
        self.assertEqual(grants_for_account(hub, "development", ("Workloads", "Research"))[key],
                         {("organization", "company"), ("account", "development")})
        del hub["account"]["development"]["access"]
        self.assertEqual(grants_for_account(hub, "development", ("Workloads", "Research"))[key],
                         {("organization", "company")})

    def test_only_named_permission_sets_and_explicit_recipients(self):
        invalid = [
            {}, {"owner": {"users": ["lin"]}}, {"administrator": {}},
            {"read_only": {"groups": []}}, {"read_only": {"scope": "organization"}},
            {"read_only": {"users": ["lin", "lin"]}}, {"read_only": {"groups": ["*"]}},
            {"administrator": {"users": ["lin "]}}, {"read_only": {"groups": "Staff"}},
        ]
        hub = deepcopy(self.platform)
        for access in invalid:
            with self.subTest(access=access):
                hub["account"]["production"]["access"] = access
                self.assertFalse(self.schema.is_valid(hub))
        hub["account"]["production"]["access"] = {"read_only": {"groups": ["Staff"], "users": ["lin"]}}
        self.schema.validate(hub)

    def test_groups_require_an_explicit_roster_of_existing_usernames(self):
        hub = deepcopy(self.platform)
        for group in [{}, {"display_name": "Team"}, {"display_name": "Team", "members": ["*"]},
                      {"display_name": "Team", "members": ["lin", "lin"]},
                      {"display_name": "Team", "members": ["lin"], "password": "example"},
                      {"display_name": "Team", "members": [{"group": "Nested"}]}]:
            with self.subTest(group=group):
                hub["managed_group"] = {"team": group}
                self.assertFalse(self.schema.is_valid(hub))
        hub["managed_group"] = {"team": {"display_name": "Team", "members": []}}
        self.schema.validate(hub)
        hub["managed_group"]["other"] = {"display_name": "Team", "members": ["lin"]}
        with self.assertRaisesRegex(ValueError, "same display name"):
            check_workforce_references(hub)

    def test_placement_is_unique_and_references_registered_accounts(self):
        hub = deepcopy(self.platform)
        root = hub["organization"]["company"]
        root["accounts"] = ["unknown"]
        with self.assertRaisesRegex(ValueError, "unknown account"):
            check_workforce_references(hub)
        hub["account"]["alias"] = deepcopy(hub["account"]["development"])
        root["accounts"] = ["alias"]
        with self.assertRaisesRegex(ValueError, "duplicate placement"):
            check_workforce_references(hub)
        for tree in [{"one": {}, "two": {}}, {"one": {"ou": {"*": {}}}},
                     {"one": {"ou": {"Research": {"unexpected": True}}}}]:
            with self.subTest(tree=tree):
                self.assertFalse(self.schema.is_valid(dict(hub, organization=tree)))

    def test_duplicate_nested_blocks_are_rejected_before_normalization(self):
        for blocks, duplicate in [
            ('ou "Research" {}\nou "Research" {}', "duplicate ou Research"),
            ('access "read_only" { users = ["a"] }\naccess "read_only" { users = ["b"] }',
             "duplicate access read_only"),
        ]:
            with self.subTest(duplicate=duplicate):
                doc = hcl2.loads(
                    'organization "company" {\n' + blocks + '\n}',
                    serialization_options=HCL_VALUE_OPTIONS,
                )
                with self.assertRaisesRegex(ValueError, duplicate):
                    normalize_blocks(doc, ["organization"], "organizations.hcl")

    def test_platform_and_project_have_only_one_authoring_form(self):
        self.assertFalse(self.schema.is_valid(dict(self.platform, account_access={})))
        self.assertFalse(self.schema.is_valid(dict(self.platform, registries=["access"])))
        project_schema = validator("project")
        project = read_fixture(EXAMPLES / "rejected" / "account-access.hcl", ["account"])
        errors = list(project_schema.iter_errors(project))
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].validator, "additionalProperties")
        self.assertIn("'account'", errors[0].message)
        for kind in ("organization", "managed_group"):
            with self.subTest(kind=kind):
                forbidden = {kind: self.platform[kind], "contract_version": project["contract_version"],
                             "project": project["project"]}
                self.assertFalse(project_schema.is_valid(forbidden))
