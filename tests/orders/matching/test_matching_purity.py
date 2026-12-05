"""Import-boundary tests of the pure order modules and the package modules."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]

PURE_MODULES = (
    "quicken_helper/orders/model.py",
    "quicken_helper/orders/invariants.py",
    "quicken_helper/orders/transactions.py",
    "quicken_helper/orders/matching/targets.py",
    "quicken_helper/orders/matching/candidates.py",
    "quicken_helper/orders/matching/assign.py",
)
PACKAGE_INITS = (
    "quicken_helper/orders/__init__.py",
    "quicken_helper/orders/matching/__init__.py",
)
FORBIDDEN_PREFIXES = (
    "sqlalchemy",
    "quicken_helper.storage",
    "quicken_helper.settings",
    "quicken_helper.sidecar",
    "quicken_helper.controllers",
    "quicken_helper.orders.repository",
    "quicken_helper.orders.match_repository",
    "quicken_helper.orders.qif_source",
    "quicken_helper.orders.matching.service",
    "io",
    "os",
    "pathlib",
    "socket",
    "subprocess",
    "sqlite3",
    "tempfile",
)


def _imported_modules(relative: str) -> list[str]:
    """Return the dotted names of every import statement in a source file."""
    tree = ast.parse((REPO_ROOT / relative).read_text(encoding="utf-8"))
    names: list[str] = []
    # Collect both ``import x`` and ``from x import y`` module names.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.append(node.module)
    return names


@pytest.mark.parametrize("relative", PURE_MODULES)
def test_pure_modules_import_no_storage_or_io(relative: str) -> None:
    """A pure module imports no SQLAlchemy, child 1, sidecar, or I/O module."""
    # Act
    imported = _imported_modules(relative)

    # Assert
    offending = [
        name
        for name in imported
        if any(name == p or name.startswith(p + ".") for p in FORBIDDEN_PREFIXES)
    ]
    assert offending == []


@pytest.mark.parametrize("relative", PACKAGE_INITS)
def test_package_inits_import_nothing(relative: str) -> None:
    """The package modules hold a docstring only and import nothing."""
    # Act
    tree = ast.parse((REPO_ROOT / relative).read_text(encoding="utf-8"))

    # Assert
    assert not [
        node for node in ast.walk(tree) if isinstance(node, ast.Import | ast.ImportFrom)
    ]
