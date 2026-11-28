"""Collapse the generated import sections into one ordered block per module."""

from __future__ import annotations

import ast
import pathlib
import sys

ROOT = pathlib.Path("backend/src/nou/api/v1")
DOMAINS = ("auth", "captive", "customer", "public", "isp", "superadmin")
STDLIB = {
    "annotations",
    "asyncio",
    "collections",
    "csv",
    "datetime",
    "decimal",
    "enum",
    "hashlib",
    "io",
    "json",
    "logging",
    "os",
    "re",
    "typing",
    "uuid",
}


def category(line: str) -> int:
    if line.startswith("from __future__"):
        return 0
    module = line.split()[1]
    root = module.split(".")[0]
    if root in STDLIB and not line.startswith("from nou"):
        return 1
    if root == "nou":
        return 3
    return 2


def rebuild(path: pathlib.Path) -> bool:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    lines = source.splitlines()

    doc = ""
    nodes = tree.body
    if nodes and isinstance(nodes[0], ast.Expr) and isinstance(nodes[0].value, ast.Constant):
        doc = "\n".join(lines[0 : nodes[0].end_lineno])
        nodes = nodes[1:]

    imports: list[str] = []
    seen: set[str] = set()
    last_import_end = 0
    for node in nodes:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        text = "\n".join(lines[node.lineno - 1 : node.end_lineno])
        last_import_end = max(last_import_end, node.end_lineno)
        key = " ".join(text.split())
        if key in seen:
            continue
        seen.add(key)
        imports.append(text)

    body_start = last_import_end
    while body_start < len(lines) and not lines[body_start].strip():
        body_start += 1
    body = "\n".join(lines[body_start:]).rstrip()

    ordered = sorted(enumerate(imports), key=lambda pair: (category(pair[1]), pair[0]))
    block = [line for _, line in ordered]

    parts: list[str] = []
    if doc:
        parts.append(doc.rstrip())
    if block:
        parts.append("\n".join(block))
    if body:
        parts.append(body)
    updated = "\n\n\n".join(parts) + "\n"

    ast.parse(updated)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> int:
    changed = 0
    for domain in DOMAINS:
        for path in sorted((ROOT / domain).glob("*.py")):
            if rebuild(path):
                changed += 1
    print(f"files rewritten: {changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
