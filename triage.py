"""Decide the next action for every shipment in the attempts log.

Three actions are asked for: retry tomorrow, return to seller, escalate to
support. A fourth is needed in practice, because the log also contains
shipments that already went out successfully and must not be triaged at all.

No Streamlit import here either, so the rules can be checked on their own:

    python triage.py
"""

import pandas as pd

from clean import (
    ADDRESS_ISSUE,
    CUSTOMER_UNREACHABLE,
    DAMAGED,
    DELIVERED,
    REFUSED,
    load_attempts,
)

MAX_ATTEMPTS = 3

RETRY = "RETRY_TOMORROW"
RETURN_TO_SELLER = "RETURN_TO_SELLER"
ESCALATE = "ESCALATE_TO_SUPPORT"
NO_ACTION = "NO_ACTION"

ACTIONS = [RETRY, RETURN_TO_SELLER, ESCALATE, NO_ACTION]

# Failures where another rider visit could still work.
RETRYABLE = {CUSTOMER_UNREACHABLE, ADDRESS_ISSUE}

OUTCOME_LABEL = {
    CUSTOMER_UNREACHABLE: "customer unreachable",
    ADDRESS_ISSUE: "address issue",
    REFUSED: "customer refused the parcel",
    DAMAGED: "parcel damaged",
}


def decide(attempts: pd.DataFrame) -> tuple[str, str]:
    """Return (action, reason) for one shipment, given its attempts oldest first.

    The order of the checks below is the whole decision: the first one that
    matches wins.
    """
    outcomes = list(attempts["outcome"])
    latest = attempts.iloc[-1]
    failed_count = sum(1 for outcome in outcomes if outcome != DELIVERED)

    # The latest attempt decides whether a shipment is still open, so a parcel
    # that failed on Monday and went out on Tuesday is closed.
    if latest["outcome"] == DELIVERED:
        return NO_ACTION, "Delivered on %s, nothing to do." % _stamp(latest)

    if DAMAGED in outcomes:
        return ESCALATE, "Parcel reported damaged, support has to take it over."

    # A refusal is the customer's decision, so more rider visits are wasted.
    if REFUSED in outcomes:
        return (
            RETURN_TO_SELLER,
            "Customer refused the parcel, send it back to the seller.",
        )

    # Damage and refusal are already handled, so anything left that is not a
    # delivery or a retryable failure is an outcome we have no rule for.
    unknown = [
        outcome
        for outcome in outcomes
        if outcome != DELIVERED and outcome not in RETRYABLE
    ]
    if unknown:
        return (
            ESCALATE,
            "Outcome '%s' has no rule, support needs to look at it." % unknown[-1],
        )

    if failed_count >= MAX_ATTEMPTS:
        return RETURN_TO_SELLER, "%d failed attempts, retry limit of %d reached." % (
            failed_count,
            MAX_ATTEMPTS,
        )

    return RETRY, "Attempt %d of %d failed (%s), try again tomorrow." % (
        failed_count,
        MAX_ATTEMPTS,
        OUTCOME_LABEL.get(latest["outcome"], latest["outcome"].lower()),
    )


def triage(attempts: pd.DataFrame) -> pd.DataFrame:
    """One row per shipment, carrying its action and the reason for it."""
    rows = []
    for shipment_id, group in attempts.groupby("shipment_id", sort=False):
        latest = group.iloc[-1]
        action, reason = decide(group)
        rows.append(
            {
                "shipment_id": shipment_id,
                # Shipments can move between hubs, so report the hub that
                # handled the most recent attempt.
                "hub": latest["hub"],
                "action": action,
                "reason": reason,
                "failed_attempts": int((group["outcome"] != DELIVERED).sum()),
                "last_outcome": latest["outcome"],
                "last_attempt": _stamp(latest),
                "payment_mode": latest["payment_mode"],
                "cod_amount": latest["cod_amount"],
            }
        )

    decisions = pd.DataFrame(rows, columns=_COLUMNS)
    return decisions.sort_values(["action", "shipment_id"], kind="stable").reset_index(
        drop=True
    )


_COLUMNS = [
    "shipment_id",
    "hub",
    "action",
    "reason",
    "failed_attempts",
    "last_outcome",
    "last_attempt",
    "payment_mode",
    "cod_amount",
]


def _stamp(attempt: pd.Series) -> str:
    stamp = attempt["attempted_at"]
    return "unknown time" if pd.isna(stamp) else stamp.strftime("%Y-%m-%d %H:%M")


if __name__ == "__main__":
    decisions = triage(load_attempts())
    print(decisions.to_string(index=False))
    print()
    print(decisions["action"].value_counts().to_string())
