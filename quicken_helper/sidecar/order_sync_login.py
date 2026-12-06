"""The optional stored retailer login (spec decision D3, ``### Stored login``).

The opt-in is the child 1 setting ``retailers.<id>.store_password``, written
through the injected ``update_settings`` service. The password is stored under
the child 1 key ``retailer_password_key(<id>)`` through ``set_retailer_password``;
the user name is stored under the feature-owned key
``CredentialKey("quicken_helper/retailer/<id>", "username")``.

- ``store_login``: turns the opt-in on, then stores the password and the user name.
- ``clear_login``: turns the opt-in off (the child 1 policy deletes the
  password), then deletes both keys, so it also succeeds when nothing is stored.
- ``read_login``: the stored pair when the opt-in is on and both values exist.
- ``login_status``: the opt-in and whether both values are stored.

No function logs or returns a secret except ``read_login``, whose only caller
is the main-only method ``orders.sync.login_secret``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from quicken_helper.credentials.policy import set_retailer_password
from quicken_helper.credentials.store import CredentialKey, retailer_password_key
from quicken_helper.settings.model import retailer_settings

if TYPE_CHECKING:
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.settings.model import RetailerId, Settings
    from quicken_helper.settings.store import SettingsSnapshot

__all__ = [
    "LoginStatus",
    "StoredLogin",
    "clear_login",
    "login_status",
    "read_login",
    "retailer_username_key",
    "store_login",
]

# The settings service that applies a partial change set (``update_settings``).
type UpdateSettings = Callable[[Mapping[str, object]], SettingsSnapshot]


@dataclass(frozen=True, kw_only=True)
class StoredLogin:
    """A stored user name and password of one retailer.

    Attributes:
        username: The stored user name; excluded from ``repr``.
        password: The stored password; excluded from ``repr``.
    """

    username: str = field(repr=False)
    password: str = field(repr=False)


@dataclass(frozen=True, kw_only=True)
class LoginStatus:
    """The stored-login state of one retailer, without any secret.

    Attributes:
        store_password: The opt-in setting.
        login_stored: Whether both the password and the user name are stored.
    """

    store_password: bool
    login_stored: bool


def retailer_username_key(retailer: RetailerId) -> CredentialKey:
    """Return the feature-owned vault key of a retailer user name (D3).

    Args:
        retailer: The retailer identifier.

    Returns:
        CredentialKey: ``CredentialKey("quicken_helper/retailer/<id>", "username")``.
    """
    return CredentialKey(f"quicken_helper/retailer/{retailer}", "username")


def _opt_in_change(retailer: RetailerId, enabled: bool) -> dict[str, object]:
    """Return the partial settings document that sets one retailer's opt-in.

    Args:
        retailer: The retailer identifier.
        enabled: The new ``store_password`` value.

    Returns:
        dict[str, object]: ``{"retailers": {<id>: {"store_password": enabled}}}``.
    """
    return {"retailers": {retailer: {"store_password": enabled}}}


def store_login(
    update_settings: UpdateSettings,
    store: CredentialStore,
    retailer: RetailerId,
    *,
    username: str,
    password: str,
) -> None:
    """Turn the opt-in on, then store the password and the user name.

    Args:
        update_settings: The settings update service.
        store: The credential store.
        retailer: The retailer identifier.
        username: The user name to store.
        password: The password to store.

    Returns:
        None. Side effects: one settings update and two credential writes.

    Raises:
        CredentialStoreUnavailableError: When the vault cannot be reached.
    """
    snapshot = update_settings(_opt_in_change(retailer, True))
    set_retailer_password(store, snapshot.settings, retailer, password)
    store.set(retailer_username_key(retailer), username)


def clear_login(
    update_settings: UpdateSettings, store: CredentialStore, retailer: RetailerId
) -> None:
    """Turn the opt-in off, then delete the password and the user name.

    Deleting an absent entry is not an error, so clearing succeeds when nothing
    is stored.

    Args:
        update_settings: The settings update service.
        store: The credential store.
        retailer: The retailer identifier.

    Returns:
        None. Side effects: one settings update and two credential deletions.

    Raises:
        CredentialStoreUnavailableError: When the vault cannot be reached.
    """
    update_settings(_opt_in_change(retailer, False))
    store.delete(retailer_password_key(retailer))
    store.delete(retailer_username_key(retailer))


def read_login(
    store: CredentialStore, settings: Settings, retailer: RetailerId
) -> StoredLogin | None:
    """Return the stored login when the opt-in is on and both values are stored.

    Args:
        store: The credential store.
        settings: The current settings.
        retailer: The retailer identifier.

    Returns:
        StoredLogin | None: The pair, or ``None`` when the opt-in is off or a
        value is missing.

    Raises:
        CredentialStoreUnavailableError: When the vault cannot be reached.
    """
    if not retailer_settings(settings, retailer).store_password:
        return None
    password = store.get(retailer_password_key(retailer))
    username = store.get(retailer_username_key(retailer))
    if password is None or username is None:
        return None
    return StoredLogin(username=username, password=password)


def login_status(
    store: CredentialStore, settings: Settings, retailer: RetailerId
) -> LoginStatus:
    """Return the opt-in and whether both values are stored.

    Args:
        store: The credential store.
        settings: The current settings.
        retailer: The retailer identifier.

    Returns:
        LoginStatus: The state, without any secret.

    Raises:
        CredentialStoreUnavailableError: When the vault cannot be reached.
    """
    stored = (
        store.get(retailer_password_key(retailer)) is not None
        and store.get(retailer_username_key(retailer)) is not None
    )
    return LoginStatus(
        store_password=retailer_settings(settings, retailer).store_password,
        login_stored=stored,
    )
