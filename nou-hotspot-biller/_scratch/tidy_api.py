"""Remove unused imports from the split API modules using only the stdlib."""

from __future__ import annotations

import ast
import pathlib
import sys

ROOT = pathlib.Path("backend/src/nou/api/v1")
DOMAINS = ("auth", "captive", "customer", "public", "isp", "superadmin")
MAX_LINE = 100


def used_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    return names


def import_line(node: ast.stmt, kept: list[ast.alias]) -> str:
    parts: list[str] = []
    for alias in kept:
        parts.append(alias.name if alias.asname is None else f"{alias.name} as {alias.asname}")
    if isinstance(node, ast.ImportFrom):
        module = "." * (node.level or 0) + (node.module or "")
        line = f"from {module} import {', '.join(parts)}"
    else:
        line = f"import {', '.join(parts)}"
    if len(line) <= MAX_LINE:
        return line
    dots = "." * (node.level or 0)
    prefix = f"from {dots}{node.module or ''} import ("
    body = "\n".join(f"    {part}," for part in sorted(parts, key=str.lower))
    return f"{prefix}\n{body}\n)"


def tidy(path: pathlib.Path) -> tuple[bool, int]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    used = used_names(tree)
    lines = source.splitlines()
    edits: list[tuple[int, int, list[str]]] = []
    removed = 0

    for node in tree.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(
            alias.name == "*" for alias in node.names
        ):
            continue
        kept = [alias for alias in node.names if (alias.asname or alias.name.split(".")[0]) in used]
        if len(kept) == len(node.names):
            continue
        removed += len(node.names) - len(kept)
        replacement = [import_line(node, kept)] if kept else []
        edits.append((node.lineno - 1, node.end_lineno, replacement))

    for start, end, replacement in reversed(edits):
        lines[start:end] = replacement

    normalized: list[str] = []
    blank_run = 0
    for index, line in enumerate(lines):
        is_blank = not line.strip()
        if is_blank:
            blank_run += 1
            continue
        top_level = line[:1] not in {" ", "\t"} and (
            line.startswith(("def ", "class ", "@")) or not line.startswith((")", "]", "}"))
        )
        keep = 0
        if normalized and top_level:
            keep = 2
        elif normalized:
            keep = min(blank_run, 1)
        previous_blank = normalized and not normalized[-1].strip()
        if keep and not previous_blank:
            normalized.extend([""] * keep)
        elif keep > blank_run:
            normalized.extend([""] * (keep - blank_run))
        normalized.append(line.rstrip())
        blank_run = 0
    normalized.append("")

    updated = "\n".join(normalized)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        return True, removed
    return False, 0


def main() -> int:
    changed = 0
    removed = 0
    for domain in DOMAINS:
        for path in sorted((ROOT / domain).glob("*.py")):
            edited, count = tidy(path)
            if edited:
                changed += 1
                removed += count
                ast.parse(path.read_text(encoding="utf-8"))
    print(f"files changed: {changed}, unused imports removed: {removed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
