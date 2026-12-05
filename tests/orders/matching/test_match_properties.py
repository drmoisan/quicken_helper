"""Hypothesis properties of ``match_orders`` over generated scenarios."""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

from hypothesis import given, settings, strategies as st

from quicken_helper.orders.matching.assign import MatchResult, match_orders
from quicken_helper.orders.matching.targets import (
    MATCH_WINDOW_DAYS,
    MatchTarget,
    TargetRef,
    build_targets,
    charge_sign_amount,
    order_targets,
)
from tests.orders.strategies import MatchScenario, match_scenarios

PROPERTY_SETTINGS = settings(derandomize=True, database=None, deadline=None)


def run(scenario: MatchScenario) -> MatchResult:
    """Run ``match_orders`` over a scenario."""
    return match_orders(
        scenario.orders,
        scenario.transactions,
        sync_start=scenario.sync_start,
        pinned=scenario.pinned,
        rejections=scenario.rejections,
    )


def targets_by_ref(scenario: MatchScenario) -> dict[TargetRef, MatchTarget]:
    """Return every target of every scenario order by its reference."""
    # Collect the targets of all orders, including pre-start orders.
    return {
        target.ref: target
        for order in scenario.orders
        for target in order_targets(order)
    }


@PROPERTY_SETTINGS
@given(scenario=match_scenarios(), data=st.data())
def test_result_invariant_under_permutation(
    scenario: MatchScenario, data: st.DataObject
) -> None:
    """The result does not depend on the order of any of the four inputs."""
    # Arrange
    reversed_scenario = MatchScenario(
        orders=scenario.orders[::-1],
        transactions=scenario.transactions[::-1],
        sync_start=scenario.sync_start,
        pinned=scenario.pinned[::-1],
        rejections=scenario.rejections[::-1],
    )
    permuted_scenario = MatchScenario(
        orders=tuple(data.draw(st.permutations(scenario.orders))),
        transactions=tuple(data.draw(st.permutations(scenario.transactions))),
        sync_start=scenario.sync_start,
        pinned=tuple(data.draw(st.permutations(scenario.pinned))),
        rejections=tuple(data.draw(st.permutations(scenario.rejections))),
    )

    # Act
    expected = run(scenario)

    # Assert
    assert run(reversed_scenario) == expected
    assert run(permuted_scenario) == expected


@PROPERTY_SETTINGS
@given(scenario=match_scenarios())
def test_no_key_used_twice_with_pinned(scenario: MatchScenario) -> None:
    """No key occurs twice across the pairs and the pinned pairs."""
    # Act
    result = run(scenario)

    # Assert
    keys = [pair.transaction_key for pair in result.pairs]
    keys += [pair.transaction_key for pair in scenario.pinned]
    assert len(keys) == len(set(keys))


@PROPERTY_SETTINGS
@given(scenario=match_scenarios())
def test_pairs_have_exact_signed_amount_and_window_date(
    scenario: MatchScenario,
) -> None:
    """Each pair has the exact signed amount and a date inside the window."""
    # Arrange
    targets = targets_by_ref(scenario)
    transactions = {txn.key: txn for txn in scenario.transactions}

    # Act
    result = run(scenario)

    # Assert
    # Check each pair against its target's amount and inclusive window.
    for pair in result.pairs:
        target = targets[pair.target]
        txn = transactions[pair.transaction_key]
        assert txn.amount == charge_sign_amount(target)
        assert target.window_start is not None
        assert txn.date is not None
        end = target.window_start + timedelta(days=MATCH_WINDOW_DAYS)
        assert target.window_start <= txn.date <= end


@PROPERTY_SETTINGS
@given(scenario=match_scenarios())
def test_no_target_before_sync_start(scenario: MatchScenario) -> None:
    """Pre-start orders are only counted; none of their targets is reported."""
    # Arrange
    early = [o for o in scenario.orders if o.order_date < scenario.sync_start]
    early_ids = {order.order_id for order in early}

    # Act
    result = run(scenario)

    # Assert
    reported = [pair.target for pair in result.pairs]
    reported += [review.target for review in result.reviews]
    assert all(ref.order_id not in early_ids for ref in reported)
    assert result.excluded_before_start_count == len(early)


@PROPERTY_SETTINGS
@given(scenario=match_scenarios())
def test_multi_candidate_targets_are_ambiguous(scenario: MatchScenario) -> None:
    """Every target with two or more rule-6 candidates is reviewed as ambiguous."""
    # Arrange
    pinned_refs = {pair.target for pair in scenario.pinned}
    pinned_keys = {pair.transaction_key for pair in scenario.pinned}
    rejected = {(r.target, r.transaction_key) for r in scenario.rejections}
    targets, _ = build_targets(scenario.orders, sync_start=scenario.sync_start)
    multi: set[TargetRef] = set()
    # Recompute rule 6 for every unpinned target over the unpinned transactions.
    for target in targets:
        if target.ref in pinned_refs or target.window_start is None:
            continue
        end = target.window_start + timedelta(days=MATCH_WINDOW_DAYS)
        # Count the transactions that satisfy every candidate condition.
        count = sum(
            1
            for txn in scenario.transactions
            if txn.key not in pinned_keys
            and txn.amount == charge_sign_amount(target)
            and txn.date is not None
            and target.window_start <= txn.date <= end
            and not txn.is_transfer
            and (target.ref, txn.key) not in rejected
        )
        if count >= 2:
            multi.add(target.ref)

    # Act
    result = run(scenario)

    # Assert
    reasons = {review.target: review.reason for review in result.reviews}
    assert all(reasons.get(ref) == "ambiguous" for ref in multi)


@PROPERTY_SETTINGS
@given(scenario=match_scenarios())
def test_pinned_targets_and_keys_absent(scenario: MatchScenario) -> None:
    """No pinned target or pinned key occurs in the pairs or the reviews."""
    # Arrange
    pinned_refs = {pair.target for pair in scenario.pinned}
    pinned_keys = {pair.transaction_key for pair in scenario.pinned}

    # Act
    result = run(scenario)

    # Assert
    used_refs = Counter(pair.target for pair in result.pairs)
    used_refs.update(review.target for review in result.reviews)
    used_keys = {pair.transaction_key for pair in result.pairs}
    # Gather every candidate key named by a review.
    used_keys.update(key for review in result.reviews for key in review.candidate_keys)
    assert pinned_refs.isdisjoint(used_refs)
    assert pinned_keys.isdisjoint(used_keys)
