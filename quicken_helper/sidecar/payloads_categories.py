"""Readers and serializers of the ``categories.*`` sidecar methods.

The serializers produce the ``common.schema.json`` definitions
``validation_result``, ``definition_version``, ``definition_version_active``,
and ``family_profile``. ``read_profile_param`` reads the ``categories.profile.set``
params, and ``profile_issue_error`` turns the first profile issue into -32602.
No serializer emits definition XML or any host path other than the working
copy path.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from quicken_helper.categories.profile_store import profile_document
from quicken_helper.sidecar.payloads import ParamReader, invalid_param

if TYPE_CHECKING:
    from datetime import datetime

    from quicken_helper.categories.profile import FamilyProfile
    from quicken_helper.categories.validator import ValidationResult
    from quicken_helper.categories.versions import VersionRecord
    from quicken_helper.categories.working_copy import ActiveDefinition
    from quicken_helper.sidecar.framing import JsonObject, RpcError

PROFILE_PARAM = "profile"


def serialize_validation(result: ValidationResult) -> JsonObject:
    """Return the ``validation_result`` object.

    Args:
        result: The validation result.

    Returns:
        ``{"valid", "issues"}`` with one ``{code, element_path, reason}`` per issue.
    """
    return {
        "valid": result.valid,
        # One object per issue, in the order the checks reported them.
        "issues": [
            {
                "code": issue.code,
                "element_path": issue.element_path,
                "reason": issue.reason,
            }
            for issue in result.issues
        ],
    }


def _timestamp(value: datetime) -> str:
    """Return ``value`` as ISO 8601 text with its UTC offset."""
    return value.isoformat()


def serialize_version(record: VersionRecord) -> JsonObject:
    """Return the ``definition_version`` object of a recorded version (no XML).

    Args:
        record: The recorded version.

    Returns:
        ``{"content_hash", "recorded_at", "category_count", "group_count", "source"}``.
    """
    return {
        "content_hash": record.content_hash,
        "recorded_at": _timestamp(record.recorded_at),
        "category_count": record.category_count,
        "group_count": record.group_count,
        "source": record.source.value,
    }


def serialize_active(active: ActiveDefinition) -> JsonObject:
    """Return the ``definition_version_active`` object of the active definition.

    Args:
        active: The active definition.

    Returns:
        The ``definition_version`` fields; ``source`` may also be ``history``.
    """
    return {
        "content_hash": active.content_hash,
        "recorded_at": _timestamp(active.recorded_at),
        "category_count": active.definition.category_count,
        "group_count": active.definition.group_count,
        "source": active.source.value,
    }


def serialize_profile(profile: FamilyProfile) -> JsonObject:
    """Return the ``family_profile`` object (the stored JSON form).

    Args:
        profile: The profile.

    Returns:
        ``{"schema_version", "children", "celebration_dates"}``.
    """
    return cast("JsonObject", profile_document(profile))


def read_profile_param(params: JsonObject) -> object:
    """Read the only param ``profile`` of ``categories.profile.set``.

    Args:
        params: The request params.

    Returns:
        The decoded ``profile`` object, not yet validated.

    Raises:
        RpcError: -32602 with ``param`` ``profile`` for an unknown param, a
            missing ``profile``, or a value that is not an object.
    """
    reader = ParamReader(params, (PROFILE_PARAM,))
    if not reader.has(PROFILE_PARAM):
        raise invalid_param(PROFILE_PARAM, "missing required param")
    value = cast("object", params[PROFILE_PARAM])
    if not isinstance(value, dict):
        raise invalid_param(PROFILE_PARAM, "must be an object")
    return cast("JsonObject", value)


def profile_issue_error(result: ValidationResult) -> RpcError:
    """Return the -32602 error naming the first failing profile path.

    Args:
        result: An invalid profile validation result.

    Returns:
        ``invalid_param`` with ``param`` ``profile.<element_path>`` (``profile``
        for the root) and the issue reason.
    """
    first = result.issues[0]
    # A root-level issue has an empty path, so the param is ``profile`` itself.
    path = (
        f"{PROFILE_PARAM}.{first.element_path}" if first.element_path else PROFILE_PARAM
    )
    return invalid_param(path, first.reason)
