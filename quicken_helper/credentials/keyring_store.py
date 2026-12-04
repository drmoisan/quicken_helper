"""``CredentialStore`` adapter over the ``keyring`` package.

``KeyringCredentialStore`` takes a ``KeyringApi`` (the ``keyring`` module or a
fake) and has no default, so a test never reaches the real vault. The
``keyring`` package is imported inside functions only: importing this module
does not import it, which keeps the sidecar handshake free of vault backends.
On Windows, ``default_keyring_api`` selects ``WinVaultKeyring`` explicitly
instead of relying on entry-point discovery, which the frozen build may lack.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Protocol, cast

from quicken_helper.credentials.store import (
    CredentialKey,
    CredentialStoreUnavailableError,
)

if TYPE_CHECKING:
    from collections.abc import Callable


class KeyringApi(Protocol):
    """The three ``keyring`` functions the adapter uses."""

    def get_password(self, service_name: str, username: str) -> str | None:
        """Return the password, or ``None`` when absent."""
        ...

    def set_password(self, service_name: str, username: str, password: str) -> None:
        """Store the password."""
        ...

    def delete_password(self, service_name: str, username: str) -> None:
        """Delete the password; raise ``PasswordDeleteError`` when absent."""
        ...


def _keyring_errors() -> tuple[type[Exception], type[Exception]]:
    """Return ``keyring.errors.KeyringError`` and ``PasswordDeleteError``.

    The import is deferred so that importing this module does not import
    ``keyring``.

    Returns:
        tuple[type[Exception], type[Exception]]: The base error and the
        delete-absent error.
    """
    from keyring.errors import KeyringError, PasswordDeleteError

    return KeyringError, PasswordDeleteError


class KeyringCredentialStore:
    """``CredentialStore`` backed by a ``KeyringApi``.

    Every ``KeyringError`` becomes ``CredentialStoreUnavailableError`` with a
    message naming the operation and the service label only (never the
    secret). ``PasswordDeleteError`` on delete means the entry is absent and is
    treated as success.
    """

    def __init__(self, api: KeyringApi) -> None:
        """Wrap ``api``.

        Args:
            api: The keyring module or a fake with the same functions.
        """
        self._api = api

    def _call[T](
        self, operation: str, key: CredentialKey, action: Callable[[], T]
    ) -> T:
        """Run ``action``, mapping keyring failures to the store error.

        Args:
            operation: The operation name for the message.
            key: The key being accessed (its labels are not secret).
            action: The keyring call.

        Returns:
            T: The result of ``action``.

        Raises:
            CredentialStoreUnavailableError: When the keyring raises ``KeyringError``.
        """
        keyring_error, _ = _keyring_errors()
        try:
            return action()
        except keyring_error as error:
            raise CredentialStoreUnavailableError(
                f"Credential store {operation} failed for {key.service}: "
                f"{type(error).__name__}"
            ) from None

    def get(self, key: CredentialKey) -> str | None:
        """Return the secret of ``key``, or ``None`` when absent.

        Args:
            key: The vault key.

        Returns:
            str | None: The secret or ``None``.

        Raises:
            CredentialStoreUnavailableError: When the vault cannot be read.
        """
        return self._call(
            "read", key, lambda: self._api.get_password(key.service, key.username)
        )

    def set(self, key: CredentialKey, secret: str) -> None:
        """Store ``secret`` under ``key``.

        Args:
            key: The vault key.
            secret: The secret value.

        Raises:
            CredentialStoreUnavailableError: When the vault cannot be written.
        """
        self._call(
            "write",
            key,
            lambda: self._api.set_password(key.service, key.username, secret),
        )

    def delete(self, key: CredentialKey) -> None:
        """Delete the secret of ``key``; an absent entry is success.

        Args:
            key: The vault key.

        Raises:
            CredentialStoreUnavailableError: When the vault cannot be changed.
        """
        _, delete_error = _keyring_errors()

        def delete_if_present() -> None:
            """Delete the entry, treating ``PasswordDeleteError`` as absent."""
            try:
                self._api.delete_password(key.service, key.username)
            except delete_error:
                return

        self._call("delete", key, delete_if_present)


def default_keyring_api(*, is_windows: bool | None = None) -> KeyringApi:
    """Return the ``keyring`` module configured for this host (composition roots only).

    Args:
        is_windows: The host kind; ``None`` detects it from ``os.name``.

    Returns:
        KeyringApi: The ``keyring`` module, with ``WinVaultKeyring`` selected
        on Windows.
    """
    import keyring

    # Windows uses the Credential Manager backend explicitly; other hosts keep
    # keyring's own backend discovery.
    windows = os.name == "nt" if is_windows is None else is_windows
    if windows:
        from keyring.backends.Windows import WinVaultKeyring

        keyring.set_keyring(WinVaultKeyring())
    return cast("KeyringApi", keyring)
