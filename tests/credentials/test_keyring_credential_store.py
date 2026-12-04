"""Tests for ``quicken_helper.credentials.keyring_store`` (no real vault is used)."""

from __future__ import annotations

from collections.abc import Callable

import keyring
import pytest
from keyring.backend import KeyringBackend
from keyring.backends.Windows import WinVaultKeyring
from keyring.errors import KeyringError, PasswordDeleteError

from quicken_helper.credentials.keyring_store import (
    KeyringCredentialStore,
    default_keyring_api,
)
from quicken_helper.credentials.store import (
    DATABASE_PASSWORD_KEY,
    CredentialStoreUnavailableError,
)

SECRET = "synthetic-db-secret"  # noqa: S105 - test fixture data


class FakeKeyringApi:
    """A dictionary-backed fake of the three ``keyring`` functions.

    Attributes:
        entries: Stored passwords by ``(service, username)``.
        calls: The calls received, as ``(function, service, username)``.
        error: When set, every call raises this exception.
    """

    def __init__(self, error: Exception | None = None) -> None:
        """Start empty, optionally failing every call with ``error``."""
        self.entries: dict[tuple[str, str], str] = {}
        self.calls: list[tuple[str, str, str]] = []
        self.error = error

    def _record(self, function: str, service_name: str, username: str) -> None:
        """Record a call and raise the injected error when set."""
        self.calls.append((function, service_name, username))
        if self.error is not None:
            raise self.error

    def get_password(self, service_name: str, username: str) -> str | None:
        """Return the stored password or ``None``."""
        self._record("get", service_name, username)
        return self.entries.get((service_name, username))

    def set_password(self, service_name: str, username: str, password: str) -> None:
        """Store the password."""
        self._record("set", service_name, username)
        self.entries[(service_name, username)] = password

    def delete_password(self, service_name: str, username: str) -> None:
        """Delete the password; raise ``PasswordDeleteError`` when absent."""
        self._record("delete", service_name, username)
        if (service_name, username) not in self.entries:
            raise PasswordDeleteError("absent")
        del self.entries[(service_name, username)]


def test_keyring_store_delegates_to_api() -> None:
    """Get, set, and delete call the API with the key's service and username."""
    # Arrange
    api = FakeKeyringApi()
    store = KeyringCredentialStore(api)

    # Act
    store.set(DATABASE_PASSWORD_KEY, SECRET)
    stored = store.get(DATABASE_PASSWORD_KEY)
    store.delete(DATABASE_PASSWORD_KEY)

    # Assert
    assert stored == SECRET
    assert api.entries == {}
    assert api.calls == [
        ("set", "quicken_helper/database", "postgres"),
        ("get", "quicken_helper/database", "postgres"),
        ("delete", "quicken_helper/database", "postgres"),
    ]


def test_keyring_store_absent_returns_none() -> None:
    """An absent entry reads as ``None``."""
    # Arrange
    store = KeyringCredentialStore(FakeKeyringApi())

    # Act
    result = store.get(DATABASE_PASSWORD_KEY)

    # Assert
    assert result is None


@pytest.mark.parametrize("operation", ["get", "set", "delete"])
def test_keyring_store_maps_keyring_error_to_unavailable(operation: str) -> None:
    """A ``KeyringError`` becomes ``CredentialStoreUnavailableError`` without the secret."""
    # Arrange
    store = KeyringCredentialStore(FakeKeyringApi(error=KeyringError("vault locked")))
    actions: dict[str, Callable[[], object]] = {
        "get": lambda: store.get(DATABASE_PASSWORD_KEY),
        "set": lambda: store.set(DATABASE_PASSWORD_KEY, SECRET),
        "delete": lambda: store.delete(DATABASE_PASSWORD_KEY),
    }

    # Act
    with pytest.raises(CredentialStoreUnavailableError) as caught:
        actions[operation]()

    # Assert
    assert SECRET not in str(caught.value)
    assert "quicken_helper/database" in str(caught.value)


def test_keyring_store_delete_absent_is_success() -> None:
    """Deleting an absent entry (``PasswordDeleteError``) succeeds."""
    # Arrange
    api = FakeKeyringApi()
    store = KeyringCredentialStore(api)

    # Act
    store.delete(DATABASE_PASSWORD_KEY)

    # Assert
    assert api.calls == [("delete", "quicken_helper/database", "postgres")]


def test_default_keyring_api_selects_win_vault_on_windows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On Windows the Windows Credential Manager backend is selected explicitly."""
    # Arrange
    selected: list[KeyringBackend] = []
    monkeypatch.setattr(keyring, "set_keyring", selected.append)

    # Act
    api = default_keyring_api(is_windows=True)

    # Assert
    assert api is keyring
    assert len(selected) == 1
    assert isinstance(selected[0], WinVaultKeyring)


def test_default_keyring_api_keeps_default_backend_elsewhere(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On other hosts no backend is selected, and the host kind defaults to ``os.name``."""
    # Arrange
    selected: list[KeyringBackend] = []
    monkeypatch.setattr(keyring, "set_keyring", selected.append)
    monkeypatch.setattr("quicken_helper.credentials.keyring_store.os.name", "posix")

    # Act
    explicit = default_keyring_api(is_windows=False)
    detected = default_keyring_api()

    # Assert
    assert explicit is keyring
    assert detected is keyring
    assert selected == []
