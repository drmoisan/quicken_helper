"""Handlers of the ``match.*`` methods of the sidecar protocol.

Methods: ``match.transactions.run``/``list``/``pair``/``unpair`` and
``match.categories.run``/``list``/``pair``/``unpair``. The two ``run``
methods are long-running; the other six answer synchronously.

Rules (SD11, SD12, SD13, SD22):

- Both ``run`` methods require both sides loaded (-32002) and build a new
  session inside the task; the session is stored only when the task succeeds.
- ``list``, ``pair``, and ``unpair`` require their session (-32002).
- Rows are named by zero-based index only. Bank index ``i`` is a position in
  ``DataSession.qif_txns``, Excel index ``j`` a position in
  ``DataSession.excel_txns``, and category indices are positions in the name
  lists held by the ``CategoryMatchSession``. An index outside its list is
  -32602.
- Unpairing a row that has no pair is a no-op that returns the current pairs.
"""

from __future__ import annotations

from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.sidecar.context import Handler, HandlerContext
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.payloads import (
    invalid_param,
    qif_category_records,
    read_include_reasons,
    read_index_pair,
    read_min_score,
    read_no_params,
    read_single_index,
    read_threshold,
    read_transaction_unpair_params,
    serialize_category_listing,
    serialize_excel_transaction,
    serialize_transaction,
)
from quicken_helper.sidecar.tasks import DeferredStart
from quicken_helper.utilities.progress import (
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)


def index_error(error: IndexError) -> RpcError:
    """Return the -32602 error of a controller ``IndexError``.

    The controller message has the form ``<side>_index out of range: <n>``,
    so its first word names the param.

    Args:
        error: The ``IndexError`` raised by ``MatchSession``.

    Returns:
        RpcError: -32602 naming the param, with reason ``out of range``.
    """
    return invalid_param(str(error).split(" ", 1)[0], "out of range")


def handle_transactions_run(
    context: HandlerContext, params: JsonObject
) -> DeferredStart:
    """Start ``match.transactions.run``: a new ``MatchSession`` auto-matched at ``min_score``.

    Args:
        context: The handler context.
        params: ``{"min_score"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params; -32002 when a side is not loaded.
    """
    min_score = read_min_score(params)
    state = context.state
    state.require_both_loaded()

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Match the loaded lists and store the session on success."""
        session = MatchSession(state.data.qif_txns, state.data.excel_txns)
        session.auto_match(min_score, progress=progress, cancellation=token)
        state.match_session = session
        return {
            "pair_count": len(session.pair_indices()),
            "unmatched_bank_count": len(session.unmatched_bank),
            "unmatched_excel_count": len(session.unmatched_excel),
        }

    return context.tasks.begin(operation)


def handle_transactions_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``match.transactions.list``: bank rows, Excel rows, and pairs.

    Excel rows are read from ``DataSession.excel_txns``, the list the session
    was built from (any load drops the session), so they carry ``txn_id``.
    With ``include_reasons``, unpaired bank rows add ``nonmatch_reason``.

    Args:
        context: The handler context.
        params: ``{"include_reasons"?}``.

    Returns:
        JsonObject: ``{"bank", "excel", "pairs"}``.

    Raises:
        RpcError: -32602 for invalid params; -32002 without a ``MatchSession``.
    """
    include_reasons = read_include_reasons(params)
    session = context.state.require_match_session()
    bank: list[JsonObject] = []
    # Serialize each bank row with its pair; an unpaired row may add a reason.
    for i, txn in enumerate(session.bank_txns):
        paired = session.excel_index_for(i)
        row = serialize_transaction(i, txn, paired)
        # Only an unpaired row has a non-match reason, and only on request (SD22).
        if include_reasons and paired is None:
            row["nonmatch_reason"] = session.nonmatch_reason(i)
        bank.append(row)
    # Serialize each Excel row with the bank row paired to it.
    excel = [
        serialize_excel_transaction(j, txn, session.bank_index_for(j))
        for j, txn in enumerate(context.state.data.excel_txns)
    ]
    return {"bank": bank, "excel": excel, "pairs": session.pairing_snapshot()}


def handle_transactions_pair(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Pair bank row ``bank_index`` with Excel row ``excel_index``; return the pairs.

    Raises:
        RpcError: -32602 for invalid params or an out-of-range index; -32002
            without a ``MatchSession``.
    """
    bank_index, excel_index = read_index_pair(params, "bank_index", "excel_index")
    session = context.state.require_match_session()
    try:
        session.manual_match(bank_index, excel_index)
    except IndexError as error:
        raise index_error(error) from error
    return {"pairs": session.pairing_snapshot()}


def handle_transactions_unpair(
    context: HandlerContext, params: JsonObject
) -> JsonObject:
    """Remove the pair of the given bank and/or Excel row; return the pairs.

    Raises:
        RpcError: -32602 for invalid params or an out-of-range index; -32002
            without a ``MatchSession``.
    """
    indices = read_transaction_unpair_params(params)
    session = context.state.require_match_session()
    try:
        session.manual_unmatch(bank_index=indices.first, excel_index=indices.second)
    except IndexError as error:
        raise index_error(error) from error
    return {"pairs": session.pairing_snapshot()}


def handle_categories_run(context: HandlerContext, params: JsonObject) -> DeferredStart:
    """Start ``match.categories.run``: a new ``CategoryMatchSession`` at ``threshold``.

    QIF names come from the categories of every loaded QIF transaction and
    Excel names from the loaded workbook (SD13). ``auto_match`` takes no token,
    so the token is checked before and after it.

    Args:
        context: The handler context.
        params: ``{"threshold"?}``.

    Returns:
        DeferredStart: The task reference and its start.

    Raises:
        RpcError: -32602 for invalid params; -32002 when a side is not loaded.
    """
    threshold = read_threshold(params)
    state = context.state
    excel_path = state.require_both_loaded()
    services = context.services

    def operation(progress: ProgressReporter, token: CancellationToken) -> JsonObject:
        """Extract both name lists, auto-match them, and store the session."""
        check_cancelled(token)
        qif_names = services.extract_qif_categories(
            qif_category_records(state.data.qif_txns)
        )
        excel_names = services.extract_excel_categories(excel_path)
        session = CategoryMatchSession(qif_names, excel_names)
        session.auto_match(threshold)
        check_cancelled(token)
        state.category_session = session
        unmatched_qif, unmatched_excel = session.unmatched()
        return {
            "pair_count": len(session.mapping),
            "unmatched_qif_count": len(unmatched_qif),
            "unmatched_excel_count": len(unmatched_excel),
        }

    return context.tasks.begin(operation)


def category_listing(session: CategoryMatchSession) -> JsonObject:
    """Return the ``{"qif", "excel", "pairs"}`` listing of ``session``."""
    return serialize_category_listing(
        session.qif_cats, session.excel_cats, session.mapping
    )


def handle_categories_list(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Return ``match.categories.list``: QIF rows, Excel rows, and pairs.

    Raises:
        RpcError: -32602 for any param; -32002 without a ``CategoryMatchSession``.
    """
    read_no_params(params)
    return category_listing(context.state.require_category_session())


def category_name(names: list[str], index: int, param: str) -> str:
    """Return ``names[index]``; -32602 naming ``param`` when out of range."""
    if index >= len(names):
        raise invalid_param(param, "out of range")
    return names[index]


def handle_categories_pair(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Map Excel category ``excel_index`` to QIF category ``qif_index``; return the pairs.

    Raises:
        RpcError: -32602 for invalid params, an out-of-range index, or a
            ``(False, message)`` controller result; -32002 without a
            ``CategoryMatchSession``.
    """
    excel_index, qif_index = read_index_pair(params, "excel_index", "qif_index")
    session = context.state.require_category_session()
    excel = category_name(session.excel_cats, excel_index, "excel_index")
    qif = category_name(session.qif_cats, qif_index, "qif_index")
    accepted, message = session.manual_match(excel, qif)
    # The controller reports a rejected pair as (False, message) (SD12).
    if not accepted:
        raise invalid_param("", message)
    return {"pairs": category_listing(session)["pairs"]}


def handle_categories_unpair(context: HandlerContext, params: JsonObject) -> JsonObject:
    """Remove the mapping of Excel category ``excel_index``; return the pairs.

    Raises:
        RpcError: -32602 for invalid params or an out-of-range index; -32002
            without a ``CategoryMatchSession``.
    """
    index = read_single_index(params, "excel_index")
    session = context.state.require_category_session()
    session.manual_unmatch(category_name(session.excel_cats, index, "excel_index"))
    return {"pairs": category_listing(session)["pairs"]}


# Method table of this module, merged into the dispatcher's table.
MATCH_HANDLERS: dict[str, Handler] = {
    "match.transactions.run": handle_transactions_run,
    "match.transactions.list": handle_transactions_list,
    "match.transactions.pair": handle_transactions_pair,
    "match.transactions.unpair": handle_transactions_unpair,
    "match.categories.run": handle_categories_run,
    "match.categories.list": handle_categories_list,
    "match.categories.pair": handle_categories_pair,
    "match.categories.unpair": handle_categories_unpair,
}
