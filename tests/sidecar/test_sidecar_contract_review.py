"""Contract pins of the ``review.*`` methods (SB27, E12 additivity).

The tests read the committed contract files and drive a dispatcher over the
review rig of ``review_harness``: the pre-existing method schemas and the
``common.schema.json`` ``$defs/split`` definition keep the SHA-256 values that
the upstream reconciliation record pinned at the integration-branch base, the
handshake lists the review methods with protocol version ``1.0``, the busy gate
covers the review methods, and the ``flag_reason`` and split-mode enumerations
of the schemas equal the Python enumerations. Every value is synthetic.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from review_harness import ORDER_1, example_order, make_review_rig
from review_methods import REVIEW_METHODS
from sidecar_harness import CONTRACT_ROOT, QueuedExecutor, read_json

from quicken_helper.sidecar.dispatcher import Dispatcher
from quicken_helper.sidecar.framing import MessageWriter
from quicken_helper.splits.flags import FlagReason, SplitMode

# SHA-256 of the LF-normalized UTF-8 text of each pre-existing method schema,
# from ``## SHA-256 pins`` of the upstream reconciliation record.
METHOD_SCHEMA_PINS: dict[str, str] = {
    "categories.definition.reload": "2a8bb58b7a2dc5feb5fb573623605ee80d8582b081b63f94057c8c5c34726470",
    "categories.definition.status": "0282b8da59dc484d97c99257cbad8f63030b80e1fe57c4c5b5156228a7b1251b",
    "categories.definition.validation": "bc2f1bccc8834e0b28f159e329f979d322db3fa65866bc4e33b3ae0978a9aee2",
    "categories.profile.get": "da5ac69ee8180bb8e214e906bf9ae052386d03d3e327dfbca90db84d574698d3",
    "categories.profile.set": "aa4e9147b1170dafdbd9f4f089998afa1fa3d4ce92d4027c9228aaf2397f1852",
    "categories.versions.list": "99ddff8e6cd02b97266c9181e122f2f7f3d9334ce03468c95cf099cdce51816e",
    "categorize.correction.record": "9b82da589a8ba7869444a32ec4bd9031d0e5254461375bd1a670370d789c3590",
    "categorize.cost.summary": "5204de17fd8a50ab0796d6ce463f0a2e786b1fcb9ae3859998608f80896cbabf",
    "categorize.results.list": "52428957b6888f6a20c282b6eebee35fbdc4f1d2181b6d7c639e9960b73f4cd8",
    "categorize.rules.delete": "aa57007052aadc3166cd4d92b8be75cdfd2b02f5366341c564bb9f2db63925fd",
    "categorize.rules.list": "6ab9ae885ab3877a77ecadcc20bd6d3b01126652ed8328cf7244a1943846b2bb",
    "categorize.run": "7ea1e43c51a952e92250313cba7138f961bd10b0cab517aa17d6e46c2862dfd3",
    "convert.run": "fe5191d98eeebcbebbecd5cfd0cb3d6220bae471b59f3d3f7fe7a5c24cb1abe1",
    "match.categories.list": "6fe2ea4a6196c79adf4fc8eeaa3cd375e838fba190beb945e7a05467be0aecd9",
    "match.categories.pair": "0fb622820ae6448b3bbe7939d35b4bdd38d2cf3a524bf044681b4d64594b9845",
    "match.categories.run": "967eb34d40faac80608bc452b528b58c456f66ed24e4bb00e7a4f87bcf0fd3a5",
    "match.categories.unpair": "3a1f6100b5699961fdc3dd81cab17b1788692dd9d5cc438742d991f56a791c78",
    "match.transactions.list": "cef32030bef7bc1556bcc9242c8b33c9ab0952af60f11110a9bce8fc5ec1007c",
    "match.transactions.pair": "a0349356717fe93d985bf3c2c335f28360a5ece4930fe56d1b485efcdb4c91e7",
    "match.transactions.run": "bbfdff4cffa9637c8ff18e2e473afd19fb06ba157da5f12bc3115d707dd25fe1",
    "match.transactions.unpair": "f906a4523349af8e101f448909a46ad17ae42b8647e01fda8f368c857bdc752d",
    "orders.get": "1771fa7d6af436831ba63777d97ecf0fa06a670bc34a4041754cd31e0f989774",
    "orders.list": "3c176fc4760239ce8114853797140f4cdcd26a50ef80e2308b53dc75982f62ba",
    "orders.match.list": "e3124cecac359c9b4cc8491840047ae282aa015bce2f1ca374bffd8a75bb9a49",
    "orders.match.pair": "b9e864c0c25abf031d2be6d196e7e333451e8de61ededbb99617cc38add12435",
    "orders.match.run": "ecac74f1d39b0a49d423676f8dc23b9e561626bcd66339bd240b362e8e1a4fc7",
    "orders.match.unpair": "5fc8bf180289c34768c23230621b9b27c38097541c6e449ab6ae43d264cf1798",
    "session.load_excel": "2a8aef340139a0c414ddb79027f7646937e2bd7dde0f23944de53c52c997ed32",
    "session.load_qif": "06cb3bf2d79398ffad4f49a69c78b98b6b67d6f8f62590ecb8f89314d1dbeff1",
    "session.save": "d9343186ea44db64ac565fc79b8a65d1884063700f7ee27a83cbc9b6529f035e",
    "settings.get": "49cf1ffcca965c6d3f9821d4b1d123af2ffe4b8b9d8d56157475ee48a622e07c",
    "settings.update": "cdc842de52d008fd32b984632bda6d165db26af17859dab6b0d20a4a87f6f315",
    "storage.status": "d77140250df8da774c7331189dbfc07e8545fef8983ca2900d3a666f8db841ed",
    "system.handshake": "5e9990ca951bd48c24b6ac45bbb8169867b1f2b1743f2b240b64fd7914ed3352",
    "system.ping": "1c7546bb2a4f27a631bfb707ad05dee0b677921144f1302c981fe95a71fe413c",
    "system.shutdown": "e081e70ca9f3f1d0aa2ae08b1e4b8a60809d078f3ef30ce7189d8e098913dc19",
    "task.cancel": "e0cfba4a34ef6deed8ea9b4202633de3c626f7c26147d81e431bd2edab8f5208",
}
COMMON_SPLIT_PIN = "93d594cc6218d3b1030e9f7f35b22769c7c52a0eb6f408e73fb6466be59e1693"
SPLITS_MODE_REF = "common.schema.json#/$defs/splits_mode"


def lf_text_sha256(method: str) -> str:
    """Return the SHA-256 of the LF-normalized text of one method schema file.

    Args:
        method: The method name of the schema file.

    Returns:
        The lowercase hexadecimal digest of the UTF-8 text with CRLF as LF.
    """
    path = CONTRACT_ROOT / "methods" / f"{method}.schema.json"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def review_defs() -> dict[str, Any]:
    """Return the ``$defs`` of ``review.schema.json``."""
    return read_json(CONTRACT_ROOT / "review.schema.json")["$defs"]


def test_preexisting_method_schemas_unchanged() -> None:
    """Every method schema that existed at the integration-branch base is unchanged."""
    # Arrange / Act
    # Hash each pinned schema file as the reconciliation record computed it.
    actual = {method: lf_text_sha256(method) for method in METHOD_SCHEMA_PINS}

    # Assert
    assert actual == METHOD_SCHEMA_PINS


def test_common_split_definition_unchanged() -> None:
    """The ``common.schema.json`` ``$defs/split`` definition keeps its pinned hash."""
    # Arrange
    split = read_json(CONTRACT_ROOT / "common.schema.json")["$defs"]["split"]

    # Act
    canonical = json.dumps(
        split, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # Assert
    assert digest == COMMON_SPLIT_PIN


def test_handshake_lists_review_methods_with_version_1_0() -> None:
    """The handshake reports protocol version ``1.0`` and lists every review method."""
    # Arrange
    rig = make_review_rig()
    dispatcher = Dispatcher(rig.context, MessageWriter(rig.sink))

    # Act
    dispatcher.dispatch_value(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "system.handshake",
            "params": {"protocol_version": "1.0"},
        }
    )
    rig.close()

    # Assert
    result = rig.sink.messages[-1]["result"]
    assert result["protocol_version"] == "1.0"
    assert set(REVIEW_METHODS) <= set(result["methods"])
    assert len(REVIEW_METHODS) == 7


def test_review_methods_busy_during_build_task() -> None:
    """While the build task is registered, every other review method is -32007."""
    # Arrange
    executor = QueuedExecutor()
    rig = make_review_rig(executor=executor)
    rig.add(example_order(ORDER_1), 0, rig.category)
    dispatcher = Dispatcher(rig.context, MessageWriter(rig.sink))
    dispatcher.dispatch_value(
        {"jsonrpc": "2.0", "id": 1, "method": "review.splits.build"}
    )
    others = [method for method in REVIEW_METHODS if method != "review.splits.build"]

    # Act
    # Send each other review method while the build task is still queued.
    for request_id, method in enumerate(others, start=2):
        dispatcher.dispatch_value(
            {"jsonrpc": "2.0", "id": request_id, "method": method}
        )
    executor.run_next()
    rig.close()

    # Assert
    codes = [
        message["error"]["code"] for message in rig.sink.messages if "error" in message
    ]
    assert codes == [-32007] * len(others)


def test_flag_reason_schema_enum_matches_python_enum() -> None:
    """The ``flag_reason`` enumeration of the schema equals ``FlagReason``."""
    # Arrange / Act
    schema_values = review_defs()["flag_reason"]["enum"]

    # Assert
    assert schema_values == [reason.value for reason in FlagReason]


def test_split_mode_schema_enum_matches_python_enum() -> None:
    """The split mode references ``common`` ``splits_mode``, whose enum equals ``SplitMode``."""
    # Arrange
    reference = review_defs()["split_mode"]["$ref"]
    file_name, pointer = reference.split("#")
    target = read_json(CONTRACT_ROOT / file_name)

    # Act
    # Follow the JSON pointer of the reference through the target document.
    resolved: Any = target
    for segment in pointer.strip("/").split("/"):
        resolved = resolved[segment]

    # Assert
    assert reference == SPLITS_MODE_REF
    assert resolved["enum"] == [mode.value for mode in SplitMode]
