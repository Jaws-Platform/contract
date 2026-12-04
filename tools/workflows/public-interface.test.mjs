import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { checkPublicInterface } from "./public-interface.mjs";

const before = "A storage-only project received an unknown block error for its resource declaration.";
const after = "The platform can grant the private-bucket offering and the project can request it.";
const impact = "Existing projects keep their pipeline grants. See [fixtures](examples/projects/reports.hcl).";
const unchanged = "No public interface change.";
const reason = "The diff changes the commit-message test fixtures only.";
const section = (content) => `## Public interface\n\n${content}\n\n## Verification\n\nThe checks passed.`;
const comparison = (oldInput, newInput, effect) =>
  `### Before\n\n${oldInput}\n\n### After\n\n${newInput}\n\n### Consumer impact\n\n${effect}`;

function expectProblem(body) {
  const error = checkPublicInterface(body);
  assert.equal(typeof error, "string");
  assert.match(error, /\S/);
}

test("rejects the repository template with its instructions still in comments", () => {
  const template = new URL("../../.github/pull_request_template.md", import.meta.url);
  expectProblem(readFileSync(template, "utf8"));
});

test("accepts a comparison for an additive capability", () => {
  assert.equal(checkPublicInterface(section(comparison(before, after, impact))), null);
});

test("accepts a behavior change described in prose with the same caller input", () => {
  const body = comparison(
    "A retry of the same bucket request consumed another quota slot.",
    "A retry of the same request now resumes the existing reservation.",
    "Interrupted requests can finish at the project ceiling. Project files need no edits.",
  );
  assert.equal(checkPublicInterface(section(body)), null);
});

test("requires content in each comparison subsection", () => {
  for (const body of [
    comparison("", after, impact),
    comparison(before, "<!-- describe observable behavior here -->", impact),
    comparison(before, "n/a", impact),
    comparison(before, after, "#### Migration"),
    comparison("**TODO**", after, impact),
    comparison(before, "- _n/a_", impact),
    `### Before\n\n${before}\n\n### After\n\n${after}`,
  ]) {
    expectProblem(section(body));
  }
});

test("accepts the exact unchanged sentence with a reason", () => {
  assert.equal(checkPublicInterface(section(`${unchanged} ${reason}`)), null);
  assert.equal(checkPublicInterface(section(`${unchanged}\n\n${reason}`)), null);
  assert.equal(checkPublicInterface(section(`**${unchanged}** ${reason}`)), null);
});

test("requires the unchanged sentence and a visible reason in the same section", () => {
  for (const content of [
    reason,
    unchanged,
    `No public interface changes. ${reason}`,
    `${unchanged}\n\n<!-- ${reason} -->`,
    `<!-- ${unchanged} ${reason} -->`,
    `${unchanged}\n\n### Verification`,
  ]) {
    expectProblem(section(content));
  }
});

test("ignores heading-like lines in a code example inside a completed comparison", () => {
  const sample = ["```hcl", "## Verification", "### Consumer impact", 'environment = "dev"', "```"].join("\n");
  assert.equal(checkPublicInterface(section(comparison(before, `${sample}\n\n${after}`, impact))), null);
});

test("headings inside fenced code cannot supply the section or its comparison", () => {
  const body = comparison(before, after, impact);
  expectProblem(["```markdown", section(body), "```"].join("\n"));
  expectProblem(section(["~~~markdown", body, "~~~"].join("\n")));
});

test("does not borrow comparison evidence from the next section", () => {
  expectProblem(section(comparison(before, after, "")));
  const incomplete = section(`### Before\n\n${before}`);
  expectProblem(`${incomplete}\n\n### After\n\n${after}\n\n### Consumer impact\n\n${impact}`);
});
