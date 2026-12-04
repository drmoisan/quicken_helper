"""Opt-in policy for stored retailer passwords.

A retailer password is stored only when ``retailers.<id>.store_password`` is
true, and turning that flag from true to false deletes the stored password.
"""

from __future__ import annotations

from quicken_helper.credentials.store import (
    CredentialPolicyError,
    CredentialStore,
    retailer_password_key,
)
from quicken_helper.settings.model import (
    RETAILER_IDS,
    RetailerId,
    Settings,
    retailer_settings,
)


def set_retailer_password(
    store: CredentialStore, settings: Settings, retailer_id: RetailerId, secret: str
) -> None:
    """Store a retailer password when the user opted in.

    Args:
        store: The credential store.
        settings: The current settings.
        retailer_id: The retailer identifier.
        secret: The password (never logged or included in an error).

    Raises:
        CredentialPolicyError: When the retailer's ``store_password`` is false;
            nothing is stored.
    """
    if not retailer_settings(settings, retailer_id).store_password:
        raise CredentialPolicyError(
            f"Storing the {retailer_id} password is not enabled; set "
            f"retailers.{retailer_id}.store_password to true first."
        )
    store.set(retailer_password_key(retailer_id), secret)


def apply_retailer_password_policy(
    store: CredentialStore, previous: Settings, current: Settings
) -> None:
    """Delete the stored password of each retailer whose opt-in was turned off.

    Args:
        store: The credential store.
        previous: The settings before the update.
        current: The settings after the update.
    """
    # Only a true-to-false transition removes a password; other changes keep it.
    for retailer_id in RETAILER_IDS:
        was_enabled = retailer_settings(previous, retailer_id).store_password
        is_enabled = retailer_settings(current, retailer_id).store_password
        if was_enabled and not is_enabled:
            store.delete(retailer_password_key(retailer_id))
