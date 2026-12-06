"""Tests for ``quicken_helper.storage.postgres_container`` (recording fake runner)."""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from quicken_helper.credentials import keyring_store
from quicken_helper.credentials.store import (
    DATABASE_PASSWORD_KEY,
    InMemoryCredentialStore,
)
from quicken_helper.settings.model import PostgresSettings
from quicken_helper.settings.store import InMemorySettingsFileSystem, SettingsStore
from quicken_helper.storage import postgres_container
from quicken_helper.storage.postgres_container import (
    COMPOSE_PROJECT,
    CONTAINER_NAME,
    PASSWORD_ENV,
    PORT_ENV,
    VOLUME_NAME,
    ComposeFailedError,
    ContainerError,
    ContainerOwnershipError,
    DockerEngineUnavailableError,
    DockerNotFoundError,
    PostgresContainerHelper,
    ProcessResult,
    VaultPasswordMissingError,
    build_default_helper,
    default_process_runner,
    main,
)

DOCKER = "/synthetic/bin/docker"
COMPOSE_PATH = Path("/synthetic/deploy/postgres/compose.yaml")
SETTINGS_PATH = Path("/synthetic/data/settings.json")
GENERATED = "synthetic-generated-password"  # noqa: S105 - test fixture data
VAULTED = "synthetic-vaulted-password"  # noqa: S105 - test fixture data
LOGGER_NAME = "quicken_helper.storage.postgres_container"
REPO_ROOT = Path(__file__).resolve().parents[2]


class FakeDocker:
    """Recording ``ProcessRunner`` fake answering each ``docker`` subcommand.

    Attributes:
        calls: ``(argv, extra_env)`` per call, in order.
        results: The result returned for each subcommand key: ``info``,
            ``ps-project``, ``ps-state``, ``volume``, or ``compose``.
    """

    def __init__(self, **overrides: ProcessResult) -> None:
        """Answer success, no container, and no volume unless overridden."""
        self.calls: list[tuple[list[str], dict[str, str]]] = []
        self.results: dict[str, ProcessResult] = {
            "info": ProcessResult(0, "", ""),
            "ps-project": ProcessResult(0, "", ""),
            "ps-state": ProcessResult(0, "", ""),
            "volume": ProcessResult(1, "", "no such volume"),
            "compose": ProcessResult(0, "", ""),
        }
        self.results.update(overrides)

    def __call__(
        self, argv: Sequence[str], extra_env: Mapping[str, str]
    ) -> ProcessResult:
        """Record the call and return the configured result."""
        self.calls.append((list(argv), dict(extra_env)))
        key = argv[1]
        # The two ``ps`` queries differ only by their output format.
        if key == "ps":
            key = "ps-state" if "{{.State}}" in argv else "ps-project"
        return self.results[key]

    def subcommands(self) -> list[str]:
        """Return the ``docker`` subcommand of each call."""
        # Take the first argument after the executable of every call.
        return [argv[1] for argv, _ in self.calls]


def make_helper(
    fake: FakeDocker,
    *,
    credentials: InMemoryCredentialStore | None = None,
    settings_document: dict[str, object] | None = None,
    docker_path: str | None = DOCKER,
    generated: list[str] | None = None,
) -> tuple[PostgresContainerHelper, InMemoryCredentialStore, SettingsStore]:
    """Build a helper over fakes.

    Args:
        fake: The recording runner.
        credentials: The credential store, or a fresh empty one.
        settings_document: The settings file content, or ``None`` for none.
        docker_path: The path ``which`` returns for ``docker``.
        generated: Receives one entry per password-factory call.

    Returns:
        tuple: The helper, its credential store, and its settings store.
    """
    files: dict[Path, str] = {}
    if settings_document is not None:
        files[SETTINGS_PATH] = json.dumps(settings_document)
    settings = SettingsStore(
        path=SETTINGS_PATH, file_system=InMemorySettingsFileSystem(files=files)
    )
    store = credentials or InMemoryCredentialStore()
    calls = generated if generated is not None else []

    def password_factory() -> str:
        """Record the call and return the synthetic password."""
        calls.append(GENERATED)
        return GENERATED

    helper = PostgresContainerHelper(
        runner=fake,
        which=lambda name: docker_path if name == "docker" else None,
        credentials=store,
        settings=settings,
        password_factory=password_factory,
        compose_path=COMPOSE_PATH,
    )
    return helper, store, settings


def vaulted_store() -> InMemoryCredentialStore:
    """Return a credential store holding the synthetic vaulted password."""
    store = InMemoryCredentialStore()
    store.set(DATABASE_PASSWORD_KEY, VAULTED)
    return store


def test_up_runs_checks_and_compose_with_password_in_environment_only() -> None:
    """``up`` checks Docker and passes the password only in the environment."""
    # Arrange
    fake = FakeDocker()
    helper, _, _ = make_helper(fake)

    # Act
    helper.up()

    # Assert
    assert fake.subcommands() == ["info", "ps", "volume", "compose"]
    assert fake.calls[2][0] == [DOCKER, "volume", "inspect", VOLUME_NAME]
    compose_argv, compose_env = fake.calls[3]
    assert compose_argv == [
        DOCKER,
        "compose",
        "-f",
        str(COMPOSE_PATH),
        "-p",
        COMPOSE_PROJECT,
        "up",
        "-d",
        "--wait",
    ]
    assert compose_env == {PASSWORD_ENV: GENERATED, PORT_ENV: "55432"}
    assert all(GENERATED not in " ".join(argv) for argv, _ in fake.calls)
    assert all(env == {} for _, env in fake.calls[:3])


def test_up_generates_password_only_when_vault_and_volume_absent() -> None:
    """A password is generated and vaulted only with no vault entry and no volume."""
    # Arrange
    generated: list[str] = []
    helper, store, settings = make_helper(FakeDocker(), generated=generated)

    # Act
    helper.up()

    # Assert
    assert generated == [GENERATED]
    assert store.get(DATABASE_PASSWORD_KEY) == GENERATED
    assert GENERATED not in repr(settings.current())


def test_up_reuses_vaulted_password() -> None:
    """A vaulted password is reused; no volume check and no generation run."""
    # Arrange
    fake = FakeDocker()
    generated: list[str] = []
    helper, _, _ = make_helper(fake, credentials=vaulted_store(), generated=generated)

    # Act
    helper.up()

    # Assert
    assert generated == []
    assert fake.subcommands() == ["info", "ps", "compose"]
    assert fake.calls[-1][1][PASSWORD_ENV] == VAULTED


def test_up_accepts_existing_container_of_own_project() -> None:
    """A container of the helper's own Compose project is reused."""
    # Arrange
    fake = FakeDocker(**{"ps-project": ProcessResult(0, f"{COMPOSE_PROJECT}\n", "")})
    helper, _, _ = make_helper(fake, credentials=vaulted_store())

    # Act
    helper.up()

    # Assert
    assert fake.subcommands()[-1] == "compose"
    assert fake.calls[1][0][-3:] == [
        f"name=^{CONTAINER_NAME}$",
        "--format",
        '{{.Label "com.docker.compose.project"}}',
    ]


def test_up_writes_postgres_settings() -> None:
    """``up`` writes ``storage.engine`` and the connection settings."""
    # Arrange
    fake = FakeDocker()
    document: dict[str, object] = {"storage": {"postgres": {"port": 55999}}}
    helper, _, settings = make_helper(
        fake, credentials=vaulted_store(), settings_document=document
    )

    # Act
    helper.up()

    # Assert
    storage = settings.current().storage
    assert storage.engine == "postgres"
    assert storage.postgres == PostgresSettings(port=55999)
    assert fake.calls[-1][1][PORT_ENV] == "55999"


def _assert_remediation_without_secret(error: ContainerError) -> None:
    """Assert that a helper error carries remediation and no password.

    Args:
        error: The raised helper error.
    """
    message = str(error)
    assert "Remediation:" in message
    assert GENERATED not in message
    assert VAULTED not in message


def test_up_raises_docker_not_found() -> None:
    """No ``docker`` on ``PATH`` raises ``DockerNotFoundError`` and runs nothing."""
    # Arrange
    fake = FakeDocker()
    helper, _, _ = make_helper(fake, docker_path=None)

    # Act
    with pytest.raises(DockerNotFoundError) as caught:
        helper.up()

    # Assert
    _assert_remediation_without_secret(caught.value)
    assert fake.calls == []


def test_up_raises_engine_unavailable() -> None:
    """A failing ``docker info`` raises ``DockerEngineUnavailableError``."""
    # Arrange
    fake = FakeDocker(info=ProcessResult(1, "", "engine down"))
    helper, _, _ = make_helper(fake)

    # Act
    with pytest.raises(DockerEngineUnavailableError) as caught:
        helper.up()

    # Assert
    _assert_remediation_without_secret(caught.value)
    assert fake.subcommands() == ["info"]


def test_up_raises_ownership_error_and_leaves_container_untouched() -> None:
    """A same-named container of another project is reported and not touched."""
    # Arrange
    fake = FakeDocker(**{"ps-project": ProcessResult(0, "other-project\n", "")})
    helper, _, _ = make_helper(fake, credentials=vaulted_store())

    # Act
    with pytest.raises(ContainerOwnershipError) as caught:
        helper.up()

    # Assert
    _assert_remediation_without_secret(caught.value)
    assert fake.subcommands() == ["info", "ps"]


def test_up_raises_vault_password_missing() -> None:
    """An existing volume without a vaulted password raises and generates nothing."""
    # Arrange
    fake = FakeDocker(volume=ProcessResult(0, "[]", ""))
    generated: list[str] = []
    helper, store, _ = make_helper(fake, generated=generated)

    # Act
    with pytest.raises(VaultPasswordMissingError) as caught:
        helper.up()

    # Assert
    _assert_remediation_without_secret(caught.value)
    assert generated == []
    assert store.get(DATABASE_PASSWORD_KEY) is None
    assert "compose" not in fake.subcommands()


def test_up_raises_compose_failed() -> None:
    """A failing ``docker compose up`` raises and writes no settings."""
    # Arrange
    fake = FakeDocker(compose=ProcessResult(1, "", "failed"))
    helper, _, settings = make_helper(fake, credentials=vaulted_store())

    # Act
    with pytest.raises(ComposeFailedError) as caught:
        helper.up()

    # Assert
    _assert_remediation_without_secret(caught.value)
    assert settings.current().storage.engine == "sqlite"


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [("running\n", "running"), ("exited\n", "stopped"), ("", "absent")],
)
def test_status_reports_running_stopped_absent(stdout: str, expected: str) -> None:
    """``status`` maps the owned container state to running, stopped, or absent."""
    # Arrange
    fake = FakeDocker(**{"ps-state": ProcessResult(0, stdout, "")})
    helper, _, _ = make_helper(fake)

    # Act
    state = helper.status()

    # Assert
    assert state == expected
    assert f"label=com.docker.compose.project={COMPOSE_PROJECT}" in fake.calls[-1][0]


def test_main_maps_outcomes_to_exit_codes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``main`` returns 0 on success, 1 on a helper error, and 2 on misuse."""
    # Arrange
    helpers = [
        make_helper(FakeDocker(), credentials=vaulted_store())[0],
        make_helper(FakeDocker(), docker_path=None)[0],
        make_helper(FakeDocker(**{"ps-state": ProcessResult(0, "running", "")}))[0],
    ]
    monkeypatch.setattr(postgres_container, "build_default_helper", helpers.pop)
    monkeypatch.setattr(sys, "argv", ["prog", "status"])

    # Act
    status_code = main()
    status_output = capsys.readouterr()
    failure_code = main(["up"])
    failure_output = capsys.readouterr()
    success_code = main(["up"])
    usage_codes = [main([]), main(["bogus"]), main(["up", "extra"])]

    # Assert
    assert (status_code, status_output.out) == (0, "running\n")
    assert failure_code == 1
    assert "Remediation:" in failure_output.err
    assert VAULTED not in failure_output.err
    assert success_code == 0
    assert usage_codes == [2, 2, 2]


def test_default_process_runner_uses_subprocess_without_shell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default runner calls ``subprocess.run`` without a shell and merges env."""
    # Arrange
    recorded: list[tuple[list[str], dict[str, object]]] = []

    def fake_run(argv: list[str], **kwargs: object) -> SimpleNamespace:
        """Record the call and return a completed-process stand-in."""
        recorded.append((argv, kwargs))
        return SimpleNamespace(returncode=3, stdout="out", stderr="err")

    monkeypatch.setattr(postgres_container.subprocess, "run", fake_run)
    monkeypatch.setenv("SYNTHETIC_INHERITED", "inherited")

    # Act
    result = default_process_runner([DOCKER, "info"], {"SYNTHETIC_EXTRA": "extra"})

    # Assert
    assert result == ProcessResult(3, "out", "err")
    argv, kwargs = recorded[0]
    assert argv == [DOCKER, "info"]
    assert kwargs["shell"] is False
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["check"] is False
    env = cast("dict[str, str]", kwargs["env"])
    assert env.get("SYNTHETIC_INHERITED") == "inherited"
    assert env.get("SYNTHETIC_EXTRA") == "extra"


def test_build_default_helper_wires_without_side_effects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The production wiring builds without running a process or reading the vault."""
    # Arrange
    vault_requests: list[bool] = []

    def fake_api(*, is_windows: bool | None = None) -> SimpleNamespace:
        """Record the request and return an unused stand-in."""
        vault_requests.append(is_windows is None)
        return SimpleNamespace()

    def refuse_run(*args: object, **kwargs: object) -> None:
        """Fail if any process is started."""
        raise AssertionError(f"no process may run while wiring: {args} {kwargs}")

    monkeypatch.setattr(keyring_store, "default_keyring_api", fake_api)
    monkeypatch.setattr(postgres_container.subprocess, "run", refuse_run)
    monkeypatch.setenv("QUICKEN_HELPER_DATA_DIR", "/synthetic/data")

    # Act
    helper = build_default_helper()

    # Assert
    assert isinstance(helper, PostgresContainerHelper)
    assert vault_requests == [True]
    assert helper.compose_path == REPO_ROOT / "deploy" / "postgres" / "compose.yaml"


def test_secret_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    """The helper logs its steps at INFO and never the password."""
    # Arrange
    helper, _, _ = make_helper(FakeDocker())
    caplog.set_level(logging.INFO, logger=LOGGER_NAME)

    # Act
    helper.up()

    # Assert
    assert any(record.name == LOGGER_NAME for record in caplog.records)
    assert GENERATED not in caplog.text


def test_constants_match_compose_file() -> None:
    """The module constants equal the names in the committed compose file."""
    # Arrange
    compose_text = (REPO_ROOT / "deploy" / "postgres" / "compose.yaml").read_text(
        encoding="utf-8"
    )
    expected_fragments = [
        f"name: {COMPOSE_PROJECT}",
        f"container_name: {CONTAINER_NAME}",
        f"name: {VOLUME_NAME}",
        f"${{{PASSWORD_ENV}:?",
        f"${{{PORT_ENV}:-55432}}",
    ]

    # Act
    # Collect every constant fragment the compose file does not contain.
    missing = [part for part in expected_fragments if part not in compose_text]

    # Assert
    assert missing == []
