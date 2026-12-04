"""Tests for the committed ``deploy/postgres/compose.yaml``."""

from __future__ import annotations

import re
from pathlib import Path

COMPOSE_FILE = (
    Path(__file__).resolve().parents[3] / "deploy" / "postgres" / "compose.yaml"
)


def _compose_lines() -> list[str]:
    """Return the compose file lines without line terminators.

    Returns:
        list[str]: The lines of the committed compose file.
    """
    return COMPOSE_FILE.read_text(encoding="utf-8").splitlines()


def _section(lines: list[str], header: str, indent: int) -> list[str]:
    """Return the lines nested under one header line.

    Args:
        lines: The compose file lines.
        header: The exact header line, including its indentation.
        indent: The indentation of the header.

    Returns:
        list[str]: The lines after the header that are indented deeper.
    """
    start = lines.index(header) + 1
    body: list[str] = []
    # Collect lines until one returns to the header's indentation or less.
    for line in lines[start:]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        body.append(line)
    return body


def test_compose_file_names_dedicated_project_container_and_volume() -> None:
    """The project, container, volume, and image are the dedicated names."""
    # Arrange
    lines = _compose_lines()

    # Act
    service = _section(lines, "  postgres:", 2)
    volumes = _section(lines, "volumes:", 0)

    # Assert
    assert lines[0] == "name: quicken-helper-postgres"
    assert "    image: postgres:16" in service
    assert "    container_name: quicken-helper-postgres" in service
    assert "      - quicken-helper-pgdata:/var/lib/postgresql/data" in service
    assert volumes == ["  quicken-helper-pgdata:", "    name: quicken-helper-pgdata"]


def test_compose_file_binds_localhost_only() -> None:
    """The only published port is bound to ``127.0.0.1``."""
    # Arrange
    service = _section(_compose_lines(), "  postgres:", 2)

    # Act
    ports = _section(service, "    ports:", 4)

    # Assert
    assert ports == ['      - "127.0.0.1:${QUICKEN_HELPER_DB_PORT:-55432}:5432"']


def test_compose_file_takes_password_from_environment_only() -> None:
    """``POSTGRES_PASSWORD`` comes only from the required environment variable."""
    # Arrange
    text = COMPOSE_FILE.read_text(encoding="utf-8")

    # Act
    # Find every line that assigns the server password.
    password_lines = [
        line for line in text.splitlines() if "POSTGRES_PASSWORD:" in line
    ]

    # Assert
    assert len(password_lines) == 1
    assert re.fullmatch(
        r"\s+POSTGRES_PASSWORD: \$\{QUICKEN_HELPER_DB_PASSWORD:\?[^}]+\}",
        password_lines[0],
    )
