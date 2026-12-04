"""Tests for ``quicken_helper.credentials.store``."""

from __future__ import annotations

from typing import cast

import pytest

from quicken_helper.credentials.store import (
    CLAUDE_API_KEY,
    DATABASE_PASSWORD_KEY,
    CredentialKey,
    CredentialStoreUnavailableError,
    InMemoryCredentialStore,
    retailer_password_key,
)
from quicken_helper.settings.model import RetailerId

SECRET = "synthetic-db-secret"  # noqa: S105 - test fixture data


def test_in_memory_store_round_trip() -> None:
    """A stored secret is returned and then removed by ``delete``."""
    # Arrange
    store = InMemoryCredentialStore()

    # Act
    store.set(DATABASE_PASSWORD_KEY, SECRET)
    stored = store.get(DATABASE_PASSWORD_KEY)
    store.delete(DATABASE_PASSWORD_KEY)

    # Assert
    assert stored == SECRET
    assert store.get(DATABASE_PASSWORD_KEY) is None
    assert SECRET not in repr(store)


def test_in_memory_get_absent_returns_none() -> None:
    """Reading an absent key returns ``None``."""
    # Arrange
    store = InMemoryCredentialStore()

    # Act
    result = store.get(CLAUDE_API_KEY)

    # Assert
    assert result is None


def test_in_memory_delete_absent_is_noop() -> None:
    """Deleting an absent key succeeds; an unavailable store raises."""
    # Arrange
    store = InMemoryCredentialStore()
    unavailable = InMemoryCredentialStore(unavailable=True)

    # Act
    store.delete(CLAUDE_API_KEY)

    # Assert
    assert store.get(CLAUDE_API_KEY) is None
    with pytest.raises(CredentialStoreUnavailableError):
        unavailable.get(CLAUDE_API_KEY)


def test_documented_keys() -> None:
    """The fixed keys and the retailer key format match the documented labels."""
    # Arrange
    retailers: tuple[RetailerId, ...] = ("amazon", "target", "walmart")

    # Act
    # Build the key of every supported retailer.
    keys = [retailer_password_key(retailer) for retailer in retailers]

    # Assert
    assert DATABASE_PASSWORD_KEY == CredentialKey("quicken_helper/database", "postgres")
    assert CLAUDE_API_KEY == CredentialKey("quicken_helper/anthropic", "api_key")
    assert keys == [
        CredentialKey("quicken_helper/retailer/amazon", "password"),
        CredentialKey("quicken_helper/retailer/target", "password"),
        CredentialKey("quicken_helper/retailer/walmart", "password"),
    ]


def test_retailer_password_key_rejects_unknown_id() -> None:
    """An unknown retailer identifier raises ``ValueError``."""
    # Arrange
    unknown = cast("RetailerId", "synthetic-store")

    # Act / Assert
    with pytest.raises(ValueError, match="Unknown retailer"):
        retailer_password_key(unknown)
