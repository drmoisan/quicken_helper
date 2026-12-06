"""Tests of ``quicken_helper.orders.adapters.amazon.source``."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from export_builders import HISTORY_FILE, zip_bytes

from quicken_helper.orders.adapters.amazon import source as source_module
from quicken_helper.orders.adapters.amazon.errors import ExportLayoutError
from quicken_helper.orders.adapters.amazon.source import (
    DirectoryExportSource,
    ExportSource,
    ZipExportSource,
    list_files,
    read_file_bytes,
)

ARCHIVE_PATH = "export.zip"
PLANTED_VALUE = "PLANTEDSENTINELVALUE"


def _zip_source(data: bytes) -> ZipExportSource:
    """Return a ZIP source whose file read returns ``data``.

    Args:
        data: The archive bytes.

    Returns:
        The source.
    """
    files = {ARCHIVE_PATH: data}
    return ZipExportSource(ARCHIVE_PATH, read_bytes=files.__getitem__)


def _folder_source(files: dict[str, bytes], names: list[str]) -> DirectoryExportSource:
    """Return a folder source over an in-memory file table.

    Args:
        files: File bytes keyed by ``export/<relative path>``.
        names: The relative names the fake listing returns.

    Returns:
        The source rooted at ``export``.
    """
    return DirectoryExportSource(
        "export", list_files=lambda _root: names, read_bytes=files.__getitem__
    )


def test_flat_zip_returns_csv_entries_at_any_depth() -> None:
    """CSV entries at every depth are returned; other files are listed by name."""
    # Arrange
    data = zip_bytes(
        {
            HISTORY_FILE: b"Order ID\n",
            "Retail.CustomerReturns.1/Returns.csv": b"Order ID\n",
            "Top.CSV": b"A\n",
            "Readme.txt": b"text",
        }
    )

    # Act
    contents = _zip_source(data).read_entries()

    # Assert: entries are sorted by name.
    assert [entry.name for entry in contents.csv_entries] == [
        "Retail.CustomerReturns.1/Returns.csv",
        HISTORY_FILE,
        "Top.CSV",
    ]
    assert contents.csv_entries[1].data == b"Order ID\n"
    assert contents.other_names == ("Readme.txt",)


def test_nested_zip_is_read_from_memory_one_level() -> None:
    """A member archive is opened and its entries carry the archive prefix."""
    # Arrange
    inner = zip_bytes({"Orders/History.csv": b"Order ID\n", "x.json": b"{}"})
    data = zip_bytes({"Inner.zip": inner, "Outer.csv": b"A\n"})

    # Act
    contents = _zip_source(data).read_entries()

    # Assert
    assert [entry.name for entry in contents.csv_entries] == [
        "Inner.zip/Orders/History.csv",
        "Outer.csv",
    ]
    assert contents.other_names == ("Inner.zip/x.json",)


def test_second_nested_level_raises_layout_error() -> None:
    """An archive inside a nested archive is rejected."""
    # Arrange
    deepest = zip_bytes({"a.csv": b"A\n"})
    inner = zip_bytes({"Deeper.zip": deepest})
    data = zip_bytes({"Inner.zip": inner})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        _zip_source(data).read_entries()

    # Assert
    assert caught.value.file_name == "Inner.zip/Deeper.zip"


def test_corrupt_archive_raises_layout_error() -> None:
    """Bytes that are not an archive raise a layout error."""
    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _zip_source(b"not an archive " + PLANTED_VALUE.encode()).read_entries()


def test_corrupt_member_data_raises_layout_error() -> None:
    """A member whose stored data fails its checksum raises a layout error."""
    # Arrange: store the member uncompressed, then alter one data byte.
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("a.csv", b"Order ID\nAAAA\n")
    data = buffer.getvalue().replace(b"AAAA", b"AAAB", 1)

    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _zip_source(data).read_entries()


def test_corrupt_nested_archive_names_the_nested_archive() -> None:
    """A damaged member archive raises a layout error naming that archive."""
    # Arrange
    data = zip_bytes({"Inner.zip": b"damaged", "a.csv": b"A\n"})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        _zip_source(data).read_entries()

    # Assert
    assert "Inner.zip" in caught.value.detail


def test_entry_bound_raises_layout_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """More entries than ``MAX_ENTRIES`` raise a layout error."""
    # Arrange
    monkeypatch.setattr(source_module, "MAX_ENTRIES", 2)
    data = zip_bytes({"a.csv": b"A\n", "b.csv": b"A\n", "c.csv": b"A\n"})

    # Act / Assert
    with pytest.raises(ExportLayoutError, match="more than 2 entries"):
        _zip_source(data).read_entries()


def test_size_bound_counts_inner_archive_entries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The uncompressed size of the outer and inner entries is bounded together."""
    # Arrange: the outer members are small, the inner CSV pushes the total over.
    inner = zip_bytes({"big.csv": b"A\n" + b"1\n" * 400})
    data = zip_bytes({"Inner.zip": inner, "a.csv": b"A\n"})
    monkeypatch.setattr(source_module, "MAX_TOTAL_UNCOMPRESSED_BYTES", len(inner) + 10)

    # Act / Assert
    with pytest.raises(ExportLayoutError, match="uncompressed bytes"):
        _zip_source(data).read_entries()


def test_export_without_csv_entries_raises_export_layout_error() -> None:
    """An export with no CSV entry fails without echoing any file content."""
    # Arrange
    data = zip_bytes({"Readme.txt": PLANTED_VALUE.encode(), "Folder/": b""})

    # Act
    with pytest.raises(ExportLayoutError) as caught:
        _zip_source(data).read_entries()

    # Assert
    assert PLANTED_VALUE not in str(caught.value)
    assert PLANTED_VALUE not in caught.value.detail


def test_archive_read_error_propagates_as_os_error() -> None:
    """An unreadable archive file surfaces the ``OSError`` unchanged."""

    # Arrange
    def failing_read(_path: str) -> bytes:
        """Raise the error of a missing file."""
        raise FileNotFoundError("missing")

    source = ZipExportSource(ARCHIVE_PATH, read_bytes=failing_read)

    # Act / Assert
    with pytest.raises(FileNotFoundError):
        source.read_entries()


def test_folder_via_fake_listing_normalizes_separators() -> None:
    """A folder lists CSV entries with ``/`` names and opens a contained archive."""
    # Arrange
    archive = zip_bytes({"Returns.csv": b"Order ID\n"})
    files = {
        f"export/{HISTORY_FILE}": b"Order ID\n",
        "export/Returns.zip": archive,
    }
    names = [
        "Retail.OrderHistory.1\\Retail.OrderHistory.1.csv",
        "Returns.zip",
        "notes.txt",
    ]

    # Act
    contents = _folder_source(files, names).read_entries()

    # Assert
    assert [entry.name for entry in contents.csv_entries] == [
        HISTORY_FILE,
        "Returns.zip/Returns.csv",
    ]
    assert contents.other_names == ("notes.txt",)


def test_folder_archive_holding_an_archive_raises_layout_error() -> None:
    """An archive in a folder is the one nested level; an archive inside it fails."""
    # Arrange
    inner = zip_bytes({"Deeper.zip": zip_bytes({"a.csv": b"A\n"})})
    files = {"export/Outer.zip": inner}

    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _folder_source(files, ["Outer.zip"]).read_entries()


def test_folder_entry_bound_counts_every_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Non-CSV files of a folder count against the entry bound."""
    # Arrange
    monkeypatch.setattr(source_module, "MAX_ENTRIES", 1)
    files = {"export/a.csv": b"A\n"}

    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _folder_source(files, ["a.csv", "b.txt"]).read_entries()


def test_folder_size_bound_raises_layout_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A folder whose files exceed the size bound raises a layout error."""
    # Arrange
    monkeypatch.setattr(source_module, "MAX_TOTAL_UNCOMPRESSED_BYTES", 3)
    files = {"export/a.csv": b"A,B\n"}

    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _folder_source(files, ["a.csv"]).read_entries()


def test_folder_without_csv_raises_layout_error() -> None:
    """A folder with only non-CSV files raises a layout error."""
    # Act / Assert
    with pytest.raises(ExportLayoutError):
        _folder_source({}, ["notes.txt"]).read_entries()


def test_sources_satisfy_the_protocol() -> None:
    """Both sources are usable where an ``ExportSource`` is expected."""
    # Arrange
    sources: list[ExportSource] = [
        _zip_source(zip_bytes({"a.csv": b"A\n"})),
        _folder_source({"export/a.csv": b"A\n"}, ["a.csv"]),
    ]

    # Act: read every source.
    names = [source.read_entries().csv_entries[0].name for source in sources]

    # Assert
    assert names == ["a.csv", "a.csv"]


def test_read_file_bytes_reads_an_existing_file() -> None:
    """The production reader returns the bytes of an existing repository file."""
    # Act
    data = read_file_bytes(__file__)

    # Assert
    assert data == Path(__file__).read_bytes()


def test_list_files_walks_the_tree_with_relative_slash_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The production lister returns sorted relative names with ``/``."""

    # Arrange: a fake walk at the import location of the source module.
    def fake_walk(root: str) -> Iterator[tuple[str, list[str], list[str]]]:
        """Yield a two-level synthetic tree below ``root``."""
        yield root, ["Orders"], ["b.txt"]
        yield f"{root}/Orders", [], ["a.csv"]

    monkeypatch.setattr(source_module, "walk", fake_walk)

    # Act
    names = list_files("export")

    # Assert
    assert names == ["Orders/a.csv", "b.txt"]
