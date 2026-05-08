#!/usr/bin/env python3
"""Project audit script for data-scientist-core.

Checks:
1) Parse every .py file via ast.parse.
2) List public methods/functions (non-underscore name).
3) Count methods per file.
4) Check methods referenced by scripts/l2_router.py exist in scripts/l3_engine.py.
5) Detect unused imports.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple


ROOT = Path(__file__).resolve().parent


@dataclass
class FileAudit:
    path: str
    public_functions: List[str]
    public_methods: List[str]
    method_count: int
    unused_imports: List[str]
    parse_error: str | None = None


class ImportUsageCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.used_names: Set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        self.used_names.add(node.id)
        self.generic_visit(node)


class PublicDefCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.public_functions: List[str] = []
        self.public_methods: List[str] = []
        self.imports: Dict[str, str] = {}
        self._class_stack: List[str] = []
        self._function_depth = 0

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            bound = alias.asname or alias.name.split(".")[0]
            self.imports[bound] = f"import {alias.name}" + (f" as {alias.asname}" if alias.asname else "")

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        for alias in node.names:
            if alias.name == "*":
                continue
            bound = alias.asname or alias.name
            self.imports[bound] = f"from {module} import {alias.name}" + (f" as {alias.asname}" if alias.asname else "")

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._class_stack.append(node.name)
        self.generic_visit(node)
        self._class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._collect_func(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._collect_func(node)
        self.generic_visit(node)

    def _collect_func(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        # Only count module-level functions and direct class methods.
        if self._function_depth > 0:
            return
        if node.name.startswith("_"):
            return
        if self._class_stack:
            self.public_methods.append(f"{self._class_stack[-1]}.{node.name}")
        else:
            self.public_functions.append(node.name)

    def generic_visit(self, node: ast.AST) -> None:
        entering_function = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        if entering_function:
            self._function_depth += 1
        super().generic_visit(node)
        if entering_function:
            self._function_depth -= 1


def py_files(root: Path) -> List[Path]:
    files = [
        p for p in root.rglob("*.py")
        if ".git" not in p.parts and "__pycache__" not in p.parts
    ]
    return sorted(files)


def audit_file(path: Path) -> FileAudit:
    rel = str(path.relative_to(ROOT))
    try:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=rel)
    except Exception as e:
        return FileAudit(
            path=rel,
            public_functions=[],
            public_methods=[],
            method_count=0,
            unused_imports=[],
            parse_error=str(e),
        )

    collector = PublicDefCollector()
    collector.visit(tree)

    usage = ImportUsageCollector()
    usage.visit(tree)

    unused = [
        desc
        for bound_name, desc in sorted(collector.imports.items())
        if bound_name not in usage.used_names and not desc.startswith("from __future__ import")
    ]

    return FileAudit(
        path=rel,
        public_functions=sorted(collector.public_functions),
        public_methods=sorted(collector.public_methods),
        method_count=len(collector.public_functions) + len(collector.public_methods),
        unused_imports=unused,
    )


def extract_l2_l3_methods(l2_path: Path) -> List[str]:
    src = l2_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(l2_path))
    methods: Set[str] = set()

    class Visitor(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            # Match Pattern(..., l3_methods=[...])
            if isinstance(node.func, ast.Name) and node.func.id == "Pattern":
                for kw in node.keywords:
                    if kw.arg == "l3_methods" and isinstance(kw.value, ast.List):
                        for elt in kw.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                methods.add(elt.value)
            self.generic_visit(node)

    Visitor().visit(tree)
    return sorted(methods)


def extract_l2_pattern_count(l2_path: Path) -> int:
    src = l2_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(l2_path))
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Pattern":
            count += 1
    return count


def extract_l3_engine_methods(l3_path: Path) -> List[str]:
    src = l3_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(l3_path))
    methods: Set[str] = set()

    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            for b in node.body:
                if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and not b.name.startswith("_"):
                    methods.add(b.name)
    return sorted(methods)


def parse_claimed_counts(skill_md: Path) -> Dict[str, int]:
    text = skill_md.read_text(encoding="utf-8")
    claims: Dict[str, int] = {}

    m_l2 = re.search(r"L2[^\n]*?[（(](\d+)(?:个)?模式[）)]", text)
    m_l3 = re.search(r"L3[^\n]*?[（(](\d+)(?:个)?方法[）)]", text)
    if m_l2:
        claims["l2_modes_claimed"] = int(m_l2.group(1))
    if m_l3:
        claims["l3_methods_claimed"] = int(m_l3.group(1))
    return claims


def main() -> None:
    files = py_files(ROOT)
    audits = [audit_file(f) for f in files]

    l2_path = ROOT / "scripts" / "l2_router.py"
    l3_path = ROOT / "scripts" / "l3_engine.py"
    skill_md = ROOT / "SKILL.md"

    l2_methods = extract_l2_l3_methods(l2_path)
    l2_pattern_count = extract_l2_pattern_count(l2_path)
    l3_methods = extract_l3_engine_methods(l3_path)

    missing_in_l3 = sorted(set(l2_methods) - set(l3_methods))
    extra_in_l3_not_routed = sorted(set(l3_methods) - set(l2_methods))

    claims = parse_claimed_counts(skill_md)

    parse_errors = [
        {"file": a.path, "error": a.parse_error}
        for a in audits if a.parse_error
    ]

    methods_per_file = {a.path: a.method_count for a in audits}
    public_methods_per_file = {
        a.path: {
            "functions": a.public_functions,
            "methods": a.public_methods,
        }
        for a in audits
    }
    unused_imports = {
        a.path: a.unused_imports for a in audits if a.unused_imports
    }

    report = {
        "project_root": str(ROOT),
        "total_py_files": len(audits),
        "parse_errors": parse_errors,
        "methods_per_file": methods_per_file,
        "public_methods_per_file": public_methods_per_file,
        "unused_imports": unused_imports,
        "l2_router_l3_engine_consistency": {
            "l2_referenced_methods": l2_methods,
            "l3_available_methods": l3_methods,
            "missing_in_l3": missing_in_l3,
            "extra_in_l3_not_routed": extra_in_l3_not_routed,
        },
        "skill_claims": claims,
        "actual_counts": {
            "l2_modes_actual": l2_pattern_count,
            "l2_referenced_method_names_actual": len(l2_methods),
            "l3_methods_actual": len(l3_methods),
        },
    }

    out_path = ROOT / "audit_results.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[OK] Audited {len(audits)} Python files")
    print(f"[OK] Results written to {out_path.name}")
    print(f"[CHECK] L2 referenced methods: {len(l2_methods)}")
    print(f"[CHECK] L3 available methods: {len(l3_methods)}")
    print(f"[CHECK] Missing in L3: {len(missing_in_l3)}")
    print(f"[CHECK] Files with unused imports: {len(unused_imports)}")


if __name__ == "__main__":
    main()
