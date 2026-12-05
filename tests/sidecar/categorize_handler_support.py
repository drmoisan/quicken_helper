"""Shared helpers of the ``categorize.*`` handler tests.

The handler tests are split over two modules so that each stays below the
500-line guidance tier; both drive the seeded scenario of
``categorize_harness.make_rig`` through these helpers. Every value is
synthetic, and no helper opens a file, a network connection, or a child
process.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from categorize_harness import CategorizeRig, make_rig

from quicken_helper.sidecar.framing import RpcError

DECIMAL_TEXT = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
RigFactory = Callable[..., CategorizeRig]


def rig_factory() -> Iterator[RigFactory]:
    """Yield a rig builder and dispose the database of every rig it built.

    Each test module wraps this generator in its own ``rigs`` fixture.

    Yields:
        RigFactory: Builds one rig per call with the arguments of ``make_rig``.
    """
    built: list[CategorizeRig] = []

    def build(*script: Any, **options: Any) -> CategorizeRig:
        """Build one rig and remember it for disposal."""
        rig = make_rig(*script, **options)
        built.append(rig)
        return rig

    yield build
    # Dispose every in-memory engine the test opened.
    for rig in built:
        rig.close()


def rpc_error(rig: CategorizeRig, method: str, params: dict[str, Any]) -> RpcError:
    """Return the ``RpcError`` that the handler of ``method`` raises."""
    with pytest.raises(RpcError) as caught:
        rig.call(method, params)
    return caught.value


def progress_fractions(rig: CategorizeRig) -> list[float]:
    """Return the fraction of every ``task.progress`` notification written."""
    # Keep the progress notifications in write order.
    return [
        message["params"]["fraction"]
        for message in rig.sink.messages
        if message.get("method") == "task.progress"
    ]


def items_by_ref(rig: CategorizeRig, transaction_id: str) -> dict[str, dict[str, Any]]:
    """Return the ``categorize.results.list`` items of a transaction by reference."""
    listed = rig.call("categorize.results.list", {"transaction_id": transaction_id})
    assert listed["transaction_id"] == transaction_id
    # Index the listed items by their reference.
    return {item["item_ref"]: item for item in listed["items"]}
