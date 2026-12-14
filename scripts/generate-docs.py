"""Generate GitHub-readable references and refresh HCL excerpts in the guides."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def code(value):
    return "`" + str(value).replace("|", r"\|") + "`"


def choices(values):
    return ", ".join(map(code, values))


def shape(node):
    if "$ref" in node:
        name = node["$ref"].removeprefix("#/$defs/")
        return f"[{name}](#{name})"
    if "const" in node:
        return code(json.dumps(node["const"]))
    if "enum" in node:
        return "one of " + choices(node["enum"])
    if "oneOf" in node:
        return " or ".join(shape(part) for part in node["oneOf"])
    kind = node["type"]
    if kind == "array":
        kind = "list of " + shape(node["items"])
    if isinstance(node.get("additionalProperties"), dict):
        keys = shape(node.get("propertyNames", {"type": "string"}))
        kind = f"map from {keys} to " + shape(node["additionalProperties"])
    limits = {"minLength": "min length", "maxLength": "max length", "minimum": "minimum",
              "minItems": "min items", "format": "format", "pattern": "matches"}
    parts = [kind]
    for key, label in limits.items():
        if key in node:
            parts.append(f"{label} {code(node[key])}")
    if node.get("uniqueItems"):
        parts.append("distinct items")
    if "not" in node:
        parts.append("excludes pattern " + code(node["not"]["pattern"]))
    return ", ".join(parts)


def fields(node, prefix=""):
    for key, field in node.get("properties", {}).items():
        path = prefix + key
        required = "yes" if key in node.get("required", []) else "no"
        description = field.get("description", "").replace("|", r"\|")
        yield f"| {code(path)} | {required} | {shape(field)} | {description} |"
        yield from fields(field, path + ".")
        mapped = field.get("additionalProperties")
        if isinstance(mapped, dict):
            yield from fields(mapped, path + ".<label>.")


def workload_table(node):
    rows = ["### Fields by workload", "",
            "Every pipeline requires `workload`, and every pipeline except `container-service` requires "
            "`project_inputs`. The table lists the extra fields permitted for each workload. The project supplies `project_inputs` in HCL. A GPU request supplies `submission_inputs` at preview and may omit `optional_submission_inputs`. See the [managed GPU requirements](../gpu.md).", "",
            "| Workload | Other required fields | Other optional fields | Allowed project inputs |",
            "| --- | --- | --- | --- |"]
    for rule in node["allOf"]:
        workload = rule["if"]["properties"]["workload"]["const"]
        policy = rule["then"]
        required = policy.get("required", [])
        optional = [k for k in policy["propertyNames"]["enum"]
                    if k not in node["required"] + required + ["project_inputs"]]
        inputs = policy["properties"].get("project_inputs")
        delegated = ("—" if inputs is None else "exactly " + code(json.dumps(inputs["const"])) if "const" in inputs
                     else choices(inputs["items"]["enum"]))
        rows.append(f"| {code(workload)} | {choices(required) or '—'} | {choices(optional) or '—'} | {delegated} |")
    return rows


def reference(kind):
    source = f"schema/{kind}.schema.json"
    schema = json.loads((ROOT / source).read_text())
    version = schema["properties"]["contract_version"]["const"]
    lines = [f"# {kind.title()} field reference", "",
             f"Contract {version}. Generated from the [{kind} schema](../../{source}).", "",
             "Named HCL blocks appear as maps keyed by their label, except `stage` blocks, which are a list in "
             "written order with each label as `name`. Required fields apply within their "
             "containing object. The platform and project guides explain the checks that span declarations.", ""]
    for title, node in [("Top-level fields", schema), *schema["$defs"].items()]:
        lines.extend([f"## {title}", ""])
        for variant in node.get("oneOf", [node]):
            if "oneOf" in node:
                lines.extend([f"Choose this form for {choices(variant['required'])}." if "required" in variant
                              else f"{variant['description']} {shape(variant)}", ""])
                if "required" not in variant:
                    continue
            rows = list(fields(variant))
            if rows:
                lines.extend(["| Field | Required | Value | Description |", "| --- | --- | --- | --- |", *rows, ""])
            else:
                lines.extend([variant.get("description") or shape(variant), ""])
        if "allOf" in node:
            lines.extend([*workload_table(node), ""])
    return "\n".join(lines)


EXCERPT = re.compile(r"<!-- example: ([\w./-]+\.hcl) -->\n.*?<!-- end example -->", re.DOTALL)


def guide(path):
    def include(match):
        relative = match[1]
        source = (ROOT / "examples" / relative).resolve()
        source.relative_to(ROOT / "examples")
        return (f"<!-- example: {relative} -->\n```hcl\n{source.read_text().rstrip()}\n```\n"
                "<!-- end example -->")
    return EXCERPT.sub(include, path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report stale pages without writing")
    args = parser.parse_args()
    stale = []
    for kind in ("platform", "project"):
        manual = DOCS / f"{kind}.md"
        for path, content in [(manual, guide(manual)), (DOCS / "reference" / f"{kind}.md", reference(kind))]:
            if path.exists() and path.read_text() == content:
                continue
            if args.check:
                stale.append(str(path.relative_to(ROOT)))
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
    if stale:
        sys.exit("Run python3 scripts/generate-docs.py to refresh " + ", ".join(stale))


if __name__ == "__main__":
    main()
