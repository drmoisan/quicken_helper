"""Source scan: only model.py names shipped categories, and only the two targets (AC-13)."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.validator import load_definition

REPO_ROOT = Path(__file__).resolve().parents[2]
SCAN_ROOTS = (
    "quicken_helper/categories",
    "quicken_helper/sidecar/handlers_categories.py",
    "quicken_helper/sidecar/payloads_categories.py",
    "desktop/renderer/settings",
)
SOURCE_SUFFIXES = (".py", ".ts", ".tsx")
MODEL_FILE = "quicken_helper/categories/model.py"


def _shipped_names() -> frozenset[str]:
    """Return the category names of the shipped package data."""
    resource = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )
    definition = load_definition(resource.read_bytes()).definition
    assert definition is not None
    return definition.category_names()


def _source_files() -> list[Path]:
    """Return every production source file under the scan roots, excluding data/."""
    found: list[Path] = []
    # Expand each root: a file is taken as is, a directory is walked recursively;
    # roots created by later tasks are scanned once they exist.
    for root in SCAN_ROOTS:
        path = REPO_ROOT / root
        candidates = [path] if path.is_file() else sorted(path.rglob("*"))
        # Keep source files only and skip the shipped data directory.
        for candidate in candidates:
            relative = candidate.relative_to(REPO_ROOT).as_posix()
            if candidate.suffix in SOURCE_SUFFIXES and "/data/" not in relative:
                found.append(candidate)
    return found


def test_only_model_holds_category_names() -> None:
    """No shipped name appears in the scanned sources except the targets in model.py."""
    # Arrange
    names = _shipped_names()
    targets = {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY}
    sources = _source_files()

    # Act
    hits: list[tuple[str, str]] = []
    # Record each (file, name) pair where a shipped name occurs in a source file.
    for source in sources:
        text = source.read_text(encoding="utf-8")
        relative = source.relative_to(REPO_ROOT).as_posix()
        hits.extend((relative, name) for name in sorted(names) if name in text)

    # Assert
    assert MODEL_FILE in [
        source.relative_to(REPO_ROOT).as_posix() for source in sources
    ]
    assert sorted(hits) == sorted((MODEL_FILE, target) for target in targets)
