"""The credential store contract and its in-memory implementation.

Secrets (the database password, the Claude API key, opt-in retailer passwords)
are read and written only through ``CredentialStore``. Keys are fixed labels;
usernames are never personal data. No exception message, log record, or
``repr`` produced here contains a secret.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from quicken_helper.settings.model import RETAILER_IDS, RetailerId


@dataclass(frozen=True)
class CredentialKey:
    """The vault address of one secret.

    Attributes:
        service: The service label (for example ``quicken_helper/database``).
        username: The fixed account label within the service.
    """

    service: str
    username: str


DATABASE_PASSWORD_KEY = CredentialKey("quicken_helper/database", "postgres")
CLAUDE_API_KEY = CredentialKey("quicken_helper/anthropic", "api_key")


def retailer_password_key(retailer_id: RetailerId) -> CredentialKey:
    """Return the vault key of a retailer password.

    Args:
        retailer_id: The retailer identifier.

    Returns:
        CredentialKey: ``CredentialKey("quicken_helper/retailer/<id>", "password")``.

    Raises:
        ValueError: When ``retailer_id`` is not a supported retailer.
    """
    if retailer_id not in RETAILER_IDS:
        raise ValueError(f"Unknown retailer identifier: {retailer_id!r}")
    return CredentialKey(f"quicken_helper/retailer/{retailer_id}", "password")


class CredentialStoreUnavailableError(Exception):
    """Raised when the credential vault cannot be reached; the message holds no secret."""


class CredentialPolicyError(Exception):
    """Raised when storing a secret is not permitted by the settings."""


class CredentialStore(Protocol):
    """Reads and writes secrets by key."""

    def get(self, key: CredentialKey) -> str | None:
        """Return the secret of ``key``, or ``None`` when absent."""
        ...

    def set(self, key: CredentialKey, secret: str) -> None:
        """Store ``secret`` under ``key``."""
        ...

    def delete(self, key: CredentialKey) -> None:
        """Delete the secret of ``key``; an absent entry is not an error."""
        ...


@dataclass
class InMemoryCredentialStore:
    """In-memory ``CredentialStore`` for tests and downstream unit tests.

    Attributes:
        unavailable: When true, every operation raises
            ``CredentialStoreUnavailableError`` (simulates an unreachable vault).
    """

    unavailable: bool = False
    _secrets: dict[CredentialKey, str] = field(
        default_factory=dict[CredentialKey, str], repr=False
    )

    def _check_available(self) -> None:
        """Raise ``CredentialStoreUnavailableError`` when ``unavailable`` is set."""
        if self.unavailable:
            raise CredentialStoreUnavailableError("Credential store is unavailable.")

    def get(self, key: CredentialKey) -> str | None:
        """Return the stored secret of ``key``, or ``None``.

        Args:
            key: The vault key.

        Returns:
            str | None: The secret, or ``None`` when absent.

        Raises:
            CredentialStoreUnavailableError: When ``unavailable`` is set.
        """
        self._check_available()
        return self._secrets.get(key)

    def set(self, key: CredentialKey, secret: str) -> None:
        """Store ``secret`` under ``key``.

        Args:
            key: The vault key.
            secret: The secret value.

        Raises:
            CredentialStoreUnavailableError: When ``unavailable`` is set.
        """
        self._check_available()
        self._secrets[key] = secret

    def delete(self, key: CredentialKey) -> None:
        """Delete the secret of ``key``; an absent key is a no-op.

        Args:
            key: The vault key.

        Raises:
            CredentialStoreUnavailableError: When ``unavailable`` is set.
        """
        self._check_available()
        self._secrets.pop(key, None)
