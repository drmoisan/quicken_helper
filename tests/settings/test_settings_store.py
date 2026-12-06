"""Tests for ``quicken_helper.settings.store`` (no real file is read or written)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from types import TracebackType

import pytest

from quicken_helper.settings import store as store_module
from quicken_helper.settings.model import DEFAULT_SETTINGS
from quicken_helper.settings.store import (
    InMemorySettingsFileSystem,
    LocalSettingsFileSystem,
    SettingsIOError,
    SettingsStore,
)
from quicken_helper.settings.validation import SettingsValidationError

SETTINGS_PATH = Path("/synthetic/data/settings.json")
LOGGER_NAME = "quicken_helper.settings.store"


def _store(
    files: dict[Path, str] | None = None,
) -> tuple[SettingsStore, InMemorySettingsFileSystem]:
    """Return a store over an in-memory file system holding ``files``."""
    file_system = InMemorySettingsFileSystem(files=dict(files or {}))
    return SettingsStore(path=SETTINGS_PATH, file_system=file_system), file_system


def test_load_missing_file_returns_defaults_without_write() -> None:
    """A missing file yields the defaults with source ``defaults`` and no write."""
    # Arrange
    store, file_system = _store()

    # Act
    snapshot = store.load()

    # Assert
    assert snapshot.source == "defaults"
    assert snapshot.settings == DEFAULT_SETTINGS
    assert snapshot.errors == ()
    assert file_system.writes == []


def test_load_valid_file_returns_file_source() -> None:
    """A valid file yields its settings with source ``file``."""
    # Arrange
    store, _ = _store({SETTINGS_PATH: json.dumps({"splits": {"mode": "per_item"}})})

    # Act
    snapshot = store.load()

    # Assert
    assert snapshot.source == "file"
    assert snapshot.settings.splits.mode == "per_item"
    assert snapshot.errors == ()


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ("{not json", "$"),
        (
            json.dumps({"grocery": {"analysis_enabled": "yes"}}),
            "grocery.analysis_enabled",
        ),
        (json.dumps({"storage": {"postgres": {"port": 0}}}), "storage.postgres.port"),
        (
            json.dumps({"storage": {"postgres": {"connect_timeout_seconds": 61}}}),
            "storage.postgres.connect_timeout_seconds",
        ),
        (
            json.dumps({"orders": {"sync_start_date": "01/01/2025"}}),
            "orders.sync_start_date",
        ),
        (
            json.dumps({"categorization": {"confidence_threshold": "2"}}),
            "categorization.confidence_threshold",
        ),
        (json.dumps({"splits": {"unexpected": 1}}), "splits.unexpected"),
    ],
)
def test_load_invalid_file_reports_errors_and_keeps_file(text: str, field: str) -> None:
    """An invalid file yields defaults, every error, and is left unchanged."""
    # Arrange
    store, file_system = _store({SETTINGS_PATH: text})

    # Act
    snapshot = store.load()

    # Assert
    assert snapshot.source == "invalid_file"
    assert snapshot.settings == DEFAULT_SETTINGS
    assert [error.field for error in snapshot.errors] == [field]
    assert file_system.files[SETTINGS_PATH] == text
    assert file_system.writes == []


def test_load_invalid_file_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """One WARNING record names every invalid dotted field."""
    # Arrange
    document = {"storage": {"postgres": {"port": 0, "host": ""}}}
    store, _ = _store({SETTINGS_PATH: json.dumps(document)})
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    # Act
    store.load()

    # Assert
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert warnings[0].name == LOGGER_NAME
    assert "storage.postgres.port" in warnings[0].getMessage()
    assert "storage.postgres.host" in warnings[0].getMessage()


@pytest.mark.parametrize(
    ("files", "source"),
    [
        ({}, "defaults"),
        ({SETTINGS_PATH: "{}"}, "file"),
    ],
)
def test_load_logs_source(
    caplog: pytest.LogCaptureFixture, files: dict[Path, str], source: str
) -> None:
    """One INFO record names the load source."""
    # Arrange
    store, _ = _store(files)
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    # Act
    store.load()

    # Assert
    infos = [
        r for r in caplog.records if r.levelno == logging.INFO and r.name == LOGGER_NAME
    ]
    assert len(infos) == 1
    assert f"source={source}" in infos[0].getMessage()


def test_load_logs_preserved_unknown_top_level_keys(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The names of preserved unknown keys are logged at INFO, never their values."""
    # Arrange
    document = {"future_a": "synthetic-value-a", "future_b": {"x": "synthetic-value-b"}}
    store, _ = _store({SETTINGS_PATH: json.dumps(document)})
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    # Act
    store.load()

    # Assert
    preserved = [
        r.getMessage() for r in caplog.records if "preserved" in r.getMessage()
    ]
    assert len(preserved) == 1
    assert "future_a" in preserved[0]
    assert "future_b" in preserved[0]
    assert "synthetic-value" not in caplog.text


def test_current_returns_settings_of_last_load() -> None:
    """The first ``current`` call loads once; a later call reads no file."""
    # Arrange
    store, file_system = _store(
        {SETTINGS_PATH: json.dumps({"splits": {"mode": "per_item"}})}
    )

    # Act
    first = store.current()
    file_system.files[SETTINGS_PATH] = "{}"
    second = store.current()

    # Assert
    assert first.splits.mode == "per_item"
    assert second is first
    assert file_system.reads == [SETTINGS_PATH]


def test_load_unreadable_file_raises_settings_io_error() -> None:
    """A file that exists but cannot be read raises ``SettingsIOError``."""
    # Arrange
    file_system = InMemorySettingsFileSystem(
        files={SETTINGS_PATH: "{}"}, fail_reads=True
    )
    store = SettingsStore(path=SETTINGS_PATH, file_system=file_system)

    # Act / Assert
    with pytest.raises(SettingsIOError, match="read"):
        store.load()


def test_update_writes_merged_settings_atomically() -> None:
    """An update merges the change, creates the directory, and writes the file."""
    # Arrange
    store, file_system = _store()

    # Act
    snapshot = store.update({"storage": {"postgres": {"port": 6000}}})

    # Assert
    assert snapshot.source == "file"
    assert snapshot.settings.storage.postgres.port == 6000
    assert file_system.directories == {SETTINGS_PATH.parent}
    assert file_system.writes == [SETTINGS_PATH]
    written = json.loads(file_system.files[SETTINGS_PATH])
    assert written["storage"]["postgres"]["port"] == 6000
    assert store.current() == snapshot.settings


def test_update_rejects_invalid_change_without_write() -> None:
    """An invalid change raises ``SettingsValidationError`` and writes nothing."""
    # Arrange
    store, file_system = _store()

    # Act / Assert
    with pytest.raises(SettingsValidationError):
        store.update({"splits": {"mode": "per_order"}})
    assert file_system.writes == []
    assert store.current() == DEFAULT_SETTINGS


def test_update_preserves_unknown_top_level_keys() -> None:
    """Unknown top-level keys of the file survive an update."""
    # Arrange
    store, file_system = _store({SETTINGS_PATH: json.dumps({"future_key": [1, 2]})})

    # Act
    store.update({"grocery": {"analysis_enabled": False}})

    # Assert
    written = json.loads(file_system.files[SETTINGS_PATH])
    assert written["future_key"] == [1, 2]
    assert written["grocery"]["analysis_enabled"] is False


def test_update_failed_write_keeps_previous_file() -> None:
    """A failed atomic write raises and leaves the previous file and settings."""
    # Arrange
    previous = json.dumps({"splits": {"mode": "per_item"}})
    file_system = InMemorySettingsFileSystem(
        files={SETTINGS_PATH: previous}, fail_writes=True
    )
    store = SettingsStore(path=SETTINGS_PATH, file_system=file_system)

    # Act / Assert
    with pytest.raises(SettingsIOError, match="write"):
        store.update({"grocery": {"analysis_enabled": False}})
    assert file_system.files[SETTINGS_PATH] == previous
    assert store.current().grocery.analysis_enabled is True


INVALID_TEXT = json.dumps({"storage": {"postgres": {"port": 0}}})


@pytest.mark.parametrize(
    ("files", "source"),
    [
        ({}, "defaults"),
        ({SETTINGS_PATH: "{}"}, "file"),
        ({SETTINGS_PATH: INVALID_TEXT}, "invalid_file"),
    ],
)
def test_source_reports_source_of_last_load(
    files: dict[Path, str], source: str
) -> None:
    """``source`` loads once on the first call and reports the load source."""
    # Arrange
    store, file_system = _store(files)

    # Act
    first = store.source()
    second = store.source()

    # Assert
    assert first == second == source
    assert file_system.reads == list(files)


def test_source_is_file_after_successful_update() -> None:
    """A successful update over an invalid file makes the source ``file``."""
    # Arrange
    store, file_system = _store({SETTINGS_PATH: INVALID_TEXT})
    assert store.source() == "invalid_file"

    # Act
    store.update({"grocery": {"analysis_enabled": False}})

    # Assert
    assert store.source() == "file"
    assert file_system.writes == [SETTINGS_PATH]


def test_source_unchanged_after_failed_update() -> None:
    """A failed write over an invalid file leaves the source ``invalid_file``."""
    # Arrange
    file_system = InMemorySettingsFileSystem(
        files={SETTINGS_PATH: INVALID_TEXT}, fail_writes=True
    )
    store = SettingsStore(path=SETTINGS_PATH, file_system=file_system)

    # Act / Assert
    with pytest.raises(SettingsIOError, match="write"):
        store.update({"grocery": {"analysis_enabled": False}})
    assert store.source() == "invalid_file"
    assert file_system.files[SETTINGS_PATH] == INVALID_TEXT


def test_source_unreadable_file_raises_settings_io_error() -> None:
    """A first ``source`` call on an unreadable file raises ``SettingsIOError``."""
    # Arrange
    file_system = InMemorySettingsFileSystem(
        files={SETTINGS_PATH: "{}"}, fail_reads=True
    )
    store = SettingsStore(path=SETTINGS_PATH, file_system=file_system)

    # Act / Assert
    with pytest.raises(SettingsIOError, match="read"):
        store.source()


class _RecordingHandle:
    """A fake writable text handle that records writes, flushes, and closes."""

    def __init__(self, events: list[str]) -> None:
        """Record events into ``events``."""
        self.events = events

    def __enter__(self) -> _RecordingHandle:
        """Return the handle itself."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Record the close."""
        self.events.append("close")

    def write(self, text: str) -> int:
        """Record the written text."""
        self.events.append(f"write:{text}")
        return len(text)

    def flush(self) -> None:
        """Record the flush."""
        self.events.append("flush")

    def fileno(self) -> int:
        """Return a synthetic descriptor."""
        return 42


def test_local_file_system_writes_temp_file_then_replaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The adapter writes ``settings.json.tmp``, fsyncs it, then replaces the target."""
    # Arrange
    events: list[str] = []

    def fake_open(
        path: Path, mode: str, encoding: str, newline: str
    ) -> _RecordingHandle:
        """Record the opened path and mode."""
        events.append(f"open:{path.name}:{mode}:{encoding}:{newline!r}")
        return _RecordingHandle(events)

    def fake_replace(source: Path, target: Path) -> None:
        """Record the replace."""
        events.append(f"replace:{source.name}->{target.name}")

    def fake_mkdir(path: Path, parents: bool, exist_ok: bool) -> None:
        """Record the directory creation."""
        events.append(f"mkdir:{path.name}:{parents}:{exist_ok}")

    def fake_exists(path: Path) -> bool:
        """Report only the settings file as present."""
        return path.name == "settings.json"

    def fake_read_text(path: Path, encoding: str) -> str:
        """Return an empty settings document."""
        events.append(f"read:{path.name}:{encoding}")
        return "{}"

    def fake_fsync(descriptor: int) -> None:
        """Record the fsync."""
        events.append(f"fsync:{descriptor}")

    monkeypatch.setattr(store_module.Path, "open", fake_open)
    monkeypatch.setattr(store_module.Path, "exists", fake_exists)
    monkeypatch.setattr(store_module.Path, "read_text", fake_read_text)
    monkeypatch.setattr(store_module.Path, "mkdir", fake_mkdir)
    monkeypatch.setattr(store_module.os, "fsync", fake_fsync)
    monkeypatch.setattr(store_module.os, "replace", fake_replace)
    adapter = LocalSettingsFileSystem()

    # Act
    exists = adapter.exists(SETTINGS_PATH)
    text = adapter.read_text(SETTINGS_PATH)
    adapter.make_dirs(SETTINGS_PATH.parent)
    adapter.write_text_atomic(SETTINGS_PATH, "{}\n")

    # Assert
    assert exists is True
    assert text == "{}"
    assert events == [
        "read:settings.json:utf-8",
        "mkdir:data:True:True",
        "open:settings.json.tmp:w:utf-8:'\\n'",
        "write:{}\n",
        "flush",
        "fsync:42",
        "close",
        "replace:settings.json.tmp->settings.json",
    ]


@pytest.mark.parametrize("operation", ["read", "write", "mkdir"])
def test_local_file_system_maps_os_error(
    monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    """Every ``OSError`` of the adapter becomes ``SettingsIOError``."""

    # Arrange
    def denied(*args: object, **kwargs: object) -> None:
        """Raise a synthetic permission error."""
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(store_module.Path, "read_text", denied)
    monkeypatch.setattr(store_module.Path, "open", denied)
    monkeypatch.setattr(store_module.Path, "mkdir", denied)
    adapter = LocalSettingsFileSystem()
    actions = {
        "read": lambda: adapter.read_text(SETTINGS_PATH),
        "write": lambda: adapter.write_text_atomic(SETTINGS_PATH, "{}"),
        "mkdir": lambda: adapter.make_dirs(SETTINGS_PATH.parent),
    }

    # Act / Assert
    with pytest.raises(SettingsIOError, match="Permission denied") as caught:
        actions[operation]()
    assert isinstance(caught.value.__cause__, PermissionError)
