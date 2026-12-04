"""Docker helper for the dedicated local PostgreSQL container.

``python -m quicken_helper.storage.postgres_container up`` checks Docker,
checks container ownership, reads or generates the vaulted database password,
starts the container from ``deploy/postgres/compose.yaml`` with the password
only in the child-process environment, waits for health, and writes the
PostgreSQL connection settings with ``storage.engine = "postgres"``. ``status``
reports whether the owned container is running, stopped, or absent. Failures
raise a ``ContainerError`` whose message carries a ``Remediation:`` clause and
no secret; nothing prompts.

Logging (logger ``quicken_helper.storage.postgres_container``): each helper
step at INFO, never with the password.
"""

from __future__ import annotations

import logging
import os
import secrets
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from quicken_helper.credentials.store import DATABASE_PASSWORD_KEY, CredentialStore
from quicken_helper.settings.store import SettingsStore

LOGGER = logging.getLogger("quicken_helper.storage.postgres_container")

COMPOSE_PROJECT = "quicken-helper-postgres"
CONTAINER_NAME = "quicken-helper-postgres"
VOLUME_NAME = "quicken-helper-pgdata"
# The compose file reads both variables; they share the helper's prefix.
_ENV_PREFIX = "QUICKEN_HELPER_DB_"
PASSWORD_ENV = f"{_ENV_PREFIX}PASSWORD"
PORT_ENV = f"{_ENV_PREFIX}PORT"

ContainerState = Literal["running", "stopped", "absent"]

_PROJECT_LABEL_FORMAT = '{{.Label "com.docker.compose.project"}}'
_USAGE = "usage: python -m quicken_helper.storage.postgres_container {up|status}"


@dataclass(frozen=True)
class ProcessResult:
    """The outcome of one child process.

    Attributes:
        exit_code: The process exit code.
        stdout: The captured standard output text.
        stderr: The captured standard error text.
    """

    exit_code: int
    stdout: str
    stderr: str


ProcessRunner = Callable[[Sequence[str], Mapping[str, str]], ProcessResult]


def default_process_runner(
    argv: Sequence[str], extra_env: Mapping[str, str]
) -> ProcessResult:
    """Run a process without a shell and capture its output (thin wrapper).

    The wrapper exists so the helper can be tested with a recording fake. The
    executable in ``argv`` is resolved with ``shutil.which`` by the caller.

    Args:
        argv: The argument vector with the resolved executable first.
        extra_env: Variables added to the inherited environment.

    Returns:
        ProcessResult: The exit code and captured text output.
    """
    environment = {**os.environ, **extra_env}
    completed = (
        subprocess.run(  # noqa: S603 - static analysis can't verify runtime validation
            list(argv),
            capture_output=True,
            text=True,
            check=False,
            shell=False,
            env=environment,
        )
    )
    return ProcessResult(completed.returncode, completed.stdout, completed.stderr)


class ContainerError(Exception):
    """A container helper failure with remediation text and no secret."""


class DockerNotFoundError(ContainerError):
    """The ``docker`` executable is not on ``PATH``."""


class DockerEngineUnavailableError(ContainerError):
    """``docker info`` failed: the Docker engine is not running."""


class ContainerOwnershipError(ContainerError):
    """A container of the same name belongs to a different Compose project."""


class VaultPasswordMissingError(ContainerError):
    """The data volume exists but the credential vault has no password."""


class ComposeFailedError(ContainerError):
    """``docker compose up`` exited non-zero."""


class PostgresContainerHelper:
    """Starts and inspects the dedicated PostgreSQL container.

    Usage: build with a process runner, an executable resolver, the credential
    store, the settings store, a password factory, and the compose file path;
    call ``up()`` to start the container and configure storage, or
    ``status()`` to inspect it.

    Invariants: the password is passed only in the runner's environment
    mapping, never in an argument vector, the settings, or a log record; a
    container of another Compose project is never touched.

    Side effects: runs ``docker`` processes; ``up`` may write the vault and
    writes the settings file.

    Attributes:
        compose_path: The compose file passed to ``docker compose -f``.
    """

    def __init__(
        self,
        *,
        runner: ProcessRunner,
        which: Callable[[str], str | None],
        credentials: CredentialStore,
        settings: SettingsStore,
        password_factory: Callable[[], str],
        compose_path: Path,
    ) -> None:
        """Store the collaborators; nothing runs until ``up`` or ``status``.

        Args:
            runner: Runs one process with extra environment variables.
            which: Resolves an executable name to a path, or ``None``.
            credentials: The credential store holding the database password.
            settings: The settings store receiving the connection settings.
            password_factory: Generates a new password.
            compose_path: The path of ``deploy/postgres/compose.yaml``.
        """
        self._runner = runner
        self._which = which
        self._credentials = credentials
        self._settings = settings
        self._password_factory = password_factory
        self.compose_path = compose_path

    def _docker(self) -> str:
        """Resolve ``docker`` and confirm the engine answers.

        Returns:
            str: The resolved ``docker`` executable path.

        Raises:
            DockerNotFoundError: When ``docker`` is not on ``PATH``.
            DockerEngineUnavailableError: When ``docker info`` fails.
        """
        docker = self._which("docker")
        if docker is None:
            raise DockerNotFoundError(
                "Docker was not found on PATH. "
                "Remediation: install Docker Desktop and reopen the terminal."
            )
        LOGGER.info("Checking the Docker engine")
        if self._runner([docker, "info"], {}).exit_code != 0:
            raise DockerEngineUnavailableError(
                "The Docker engine is not running. "
                "Remediation: start Docker Desktop and run the command again."
            )
        return docker

    def _container_project(self, docker: str) -> str | None:
        """Return the Compose project label of the named container, if any.

        Args:
            docker: The resolved ``docker`` executable path.

        Returns:
            str | None: The project label, or ``None`` when no container exists.
        """
        result = self._runner(
            [
                docker,
                "ps",
                "-a",
                "--filter",
                f"name=^{CONTAINER_NAME}$",
                "--format",
                _PROJECT_LABEL_FORMAT,
            ],
            {},
        )
        lines = result.stdout.strip().splitlines()
        return lines[0].strip() if lines else None

    def _password(self, docker: str) -> str:
        """Return the vaulted password, generating one for a new volume.

        Args:
            docker: The resolved ``docker`` executable path.

        Returns:
            str: The database password.

        Raises:
            VaultPasswordMissingError: When the volume exists without a
                vaulted password.
        """
        password = self._credentials.get(DATABASE_PASSWORD_KEY)
        if password is not None:
            LOGGER.info("Using the vaulted database password")
            return password
        volume = self._runner([docker, "volume", "inspect", VOLUME_NAME], {})
        # An existing volume was initialized with a password that is now lost;
        # a new password would not open it, so the user must restore or reset.
        if volume.exit_code == 0:
            raise VaultPasswordMissingError(
                f"The volume {VOLUME_NAME} exists but the credential vault has "
                "no database password. Remediation: restore the password to the "
                f"vault, or remove the volume {VOLUME_NAME} to start empty."
            )
        password = self._password_factory()
        self._credentials.set(DATABASE_PASSWORD_KEY, password)
        LOGGER.info("Generated and vaulted a new database password")
        return password

    def up(self) -> None:
        """Start the container and configure PostgreSQL storage.

        Raises:
            DockerNotFoundError: When ``docker`` is not on ``PATH``.
            DockerEngineUnavailableError: When the engine is not running.
            ContainerOwnershipError: When the container name is taken by
                another Compose project.
            VaultPasswordMissingError: When the volume exists without a
                vaulted password.
            ComposeFailedError: When ``docker compose up`` fails.
        """
        docker = self._docker()
        project = self._container_project(docker)
        # A same-named container of another project is someone else's; it is
        # reported and left untouched. Our own project's container is reused.
        if project is not None and project != COMPOSE_PROJECT:
            raise ContainerOwnershipError(
                f"A container named {CONTAINER_NAME} belongs to another Compose "
                "project. Remediation: rename or remove that container, then "
                "run the command again."
            )
        password = self._password(docker)
        port = self._settings.current().storage.postgres.port
        LOGGER.info("Starting the %s Compose project", COMPOSE_PROJECT)
        result = self._runner(
            [
                docker,
                "compose",
                "-f",
                str(self.compose_path),
                "-p",
                COMPOSE_PROJECT,
                "up",
                "-d",
                "--wait",
            ],
            {PASSWORD_ENV: password, PORT_ENV: str(port)},
        )
        if result.exit_code != 0:
            raise ComposeFailedError(
                f"docker compose up exited with code {result.exit_code}. "
                f"Remediation: run 'docker compose -p {COMPOSE_PROJECT} logs' "
                "and fix the reported problem."
            )
        self._settings.update(
            {
                "storage": {
                    "engine": "postgres",
                    "postgres": {
                        "host": "127.0.0.1",
                        "port": port,
                        "database": "quicken_helper",
                        "user": "quicken_helper",
                    },
                }
            }
        )
        LOGGER.info("PostgreSQL storage configured on port %d", port)

    def status(self) -> ContainerState:
        """Report whether the owned container is running, stopped, or absent.

        Returns:
            ContainerState: The container state.

        Raises:
            DockerNotFoundError: When ``docker`` is not on ``PATH``.
            DockerEngineUnavailableError: When the engine is not running.
        """
        docker = self._docker()
        result = self._runner(
            [
                docker,
                "ps",
                "-a",
                "--filter",
                f"name=^{CONTAINER_NAME}$",
                "--filter",
                f"label=com.docker.compose.project={COMPOSE_PROJECT}",
                "--format",
                "{{.State}}",
            ],
            {},
        )
        state = result.stdout.strip()
        # No line means no owned container; any state other than running
        # (created, exited, paused) is reported as stopped.
        if not state:
            return "absent"
        return "running" if state == "running" else "stopped"


def build_default_helper() -> PostgresContainerHelper:
    """Build the helper with production collaborators (no process is run).

    Returns:
        PostgresContainerHelper: The helper wired to the real vault, settings
        file, ``subprocess``, and the compose file of the source checkout.
    """
    from quicken_helper.credentials.keyring_store import (
        KeyringCredentialStore,
        default_keyring_api,
    )
    from quicken_helper.settings.paths import SETTINGS_FILE_NAME, resolve_data_dir
    from quicken_helper.settings.store import LocalSettingsFileSystem

    data_dir = resolve_data_dir(os.environ)
    return PostgresContainerHelper(
        runner=default_process_runner,
        which=shutil.which,
        credentials=KeyringCredentialStore(default_keyring_api()),
        settings=SettingsStore(
            path=data_dir / SETTINGS_FILE_NAME, file_system=LocalSettingsFileSystem()
        ),
        password_factory=lambda: secrets.token_urlsafe(32),
        compose_path=Path(__file__).resolve().parents[2]
        / "deploy"
        / "postgres"
        / "compose.yaml",
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``up`` or ``status`` subcommand.

    Args:
        argv: The arguments after the program name; ``sys.argv[1:]`` when
            ``None``.

    Returns:
        int: 0 on success, 1 on a ``ContainerError``, 2 on a usage error.
    """
    arguments = list(sys.argv[1:] if argv is None else argv)
    # Exactly one known subcommand is accepted; anything else is a usage error.
    if len(arguments) != 1 or arguments[0] not in ("up", "status"):
        print(_USAGE, file=sys.stderr)
        return 2
    helper = build_default_helper()
    try:
        # Route the subcommand: ``up`` configures storage, ``status`` prints state.
        if arguments[0] == "up":
            helper.up()
            print("PostgreSQL container is running and storage is configured.")
        else:
            print(helper.status())
    except ContainerError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
