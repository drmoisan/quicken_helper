"""Tests for ``quicken_helper.credentials.policy``."""

from __future__ import annotations

import pytest

from quicken_helper.credentials.policy import (
    apply_retailer_password_policy,
    set_retailer_password,
)
from quicken_helper.credentials.store import (
    CredentialPolicyError,
    InMemoryCredentialStore,
    retailer_password_key,
)
from quicken_helper.settings.model import (
    RetailerSettings,
    RetailersSettings,
    Settings,
)

SECRET = "synthetic-retailer-secret"  # noqa: S105 - test fixture data


def _settings(amazon: bool = False, target: bool = False) -> Settings:
    """Return settings with the given amazon and target opt-in flags."""
    return Settings(
        retailers=RetailersSettings(
            amazon=RetailerSettings(store_password=amazon),
            target=RetailerSettings(store_password=target),
        )
    )


def test_set_retailer_password_requires_opt_in() -> None:
    """Without opt-in nothing is stored and the error omits the secret."""
    # Arrange
    store = InMemoryCredentialStore()

    # Act
    with pytest.raises(CredentialPolicyError) as caught:
        set_retailer_password(store, _settings(), "amazon", SECRET)

    # Assert
    assert store.get(retailer_password_key("amazon")) is None
    assert SECRET not in str(caught.value)
    assert "retailers.amazon.store_password" in str(caught.value)


def test_set_retailer_password_stores_when_opted_in() -> None:
    """With opt-in the password is stored under the retailer key."""
    # Arrange
    store = InMemoryCredentialStore()

    # Act
    set_retailer_password(store, _settings(amazon=True), "amazon", SECRET)

    # Assert
    assert store.get(retailer_password_key("amazon")) == SECRET


def test_apply_policy_deletes_password_when_opt_in_turned_off() -> None:
    """A true-to-false transition deletes the stored password."""
    # Arrange
    store = InMemoryCredentialStore()
    store.set(retailer_password_key("amazon"), SECRET)

    # Act
    apply_retailer_password_policy(
        store, previous=_settings(amazon=True), current=_settings(amazon=False)
    )

    # Assert
    assert store.get(retailer_password_key("amazon")) is None


@pytest.mark.parametrize(
    ("previous", "current"),
    [
        (_settings(amazon=True), _settings(amazon=True)),
        (_settings(amazon=False), _settings(amazon=True)),
        (_settings(amazon=False), _settings(amazon=False)),
        (_settings(amazon=True, target=True), _settings(amazon=True, target=False)),
    ],
)
def test_apply_policy_keeps_password_otherwise(
    previous: Settings, current: Settings
) -> None:
    """Every transition other than true-to-false for amazon keeps its password."""
    # Arrange
    store = InMemoryCredentialStore()
    store.set(retailer_password_key("amazon"), SECRET)

    # Act
    apply_retailer_password_policy(store, previous, current)

    # Assert
    assert store.get(retailer_password_key("amazon")) == SECRET
