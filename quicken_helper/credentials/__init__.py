"""Secrets of the desktop application, kept in the operating-system vault.

- ``store``: the ``CredentialStore`` protocol, keys, errors, and the in-memory store.
- ``policy``: the opt-in policy for retailer passwords.
- ``keyring_store``: the ``keyring`` adapter (``keyring`` is imported lazily).
"""

from quicken_helper.credentials.store import (
    CLAUDE_API_KEY,
    DATABASE_PASSWORD_KEY,
    CredentialKey,
    CredentialPolicyError,
    CredentialStore,
    CredentialStoreUnavailableError,
    InMemoryCredentialStore,
    retailer_password_key,
)

__all__ = [
    "CLAUDE_API_KEY",
    "DATABASE_PASSWORD_KEY",
    "CredentialKey",
    "CredentialPolicyError",
    "CredentialStore",
    "CredentialStoreUnavailableError",
    "InMemoryCredentialStore",
    "retailer_password_key",
]
