"""Streamlit page showing the next action for every open shipment.

    streamlit run app.py     ->  http://localhost:8501

Display only. Every decision comes from triage.py, so nothing here knows
anything about the rules.
"""

import streamlit as st

from clean import UNKNOWN_HUB, load_attempts
from triage import (
    ESCALATE,
    MAX_ATTEMPTS,
    NO_ACTION,
    RETRY,
    RETURN_TO_SELLER,
    triage,
)

ALL_HUBS = "All hubs"

ACTION_LABEL = {
    RETRY: "Retry tomorrow",
    RETURN_TO_SELLER: "Return to seller",
    ESCALATE: "Escalate to support",
    NO_ACTION: "Delivered",
}

st.set_page_config(page_title="Failed delivery triage", layout="wide")
st.title("Failed delivery triage")
st.caption("Next action for every shipment that is not delivered yet.")

attempts = load_attempts()
decisions = triage(attempts)

# Hubs in a stable order, with the unnamed hub last so it does not look like
# a real hub.
hubs = sorted(h for h in decisions["hub"].unique() if h != UNKNOWN_HUB)
if UNKNOWN_HUB in set(decisions["hub"]):
    hubs.append(UNKNOWN_HUB)

filters = st.columns([2, 2, 3])
hub = filters[0].selectbox("Hub", [ALL_HUBS] + hubs)
action_names = [ACTION_LABEL[a] for a in (RETRY, RETURN_TO_SELLER, ESCALATE)]
chosen_actions = filters[1].multiselect("Action", action_names, default=action_names)
show_delivered = filters[2].checkbox(
    "Include shipments already delivered", value=False
)

shown = decisions if hub == ALL_HUBS else decisions[decisions["hub"] == hub]

wanted = {a for a in ACTION_LABEL if ACTION_LABEL[a] in chosen_actions}
if show_delivered:
    wanted.add(NO_ACTION)
shown = shown[shown["action"].isin(wanted)]

open_shipments = shown[shown["action"] != NO_ACTION]
counts = open_shipments["action"].value_counts()

totals = st.columns(4)
totals[0].metric("Open shipments", len(open_shipments))
totals[1].metric(ACTION_LABEL[RETRY], int(counts.get(RETRY, 0)))
totals[2].metric(ACTION_LABEL[RETURN_TO_SELLER], int(counts.get(RETURN_TO_SELLER, 0)))
totals[3].metric(ACTION_LABEL[ESCALATE], int(counts.get(ESCALATE, 0)))

if shown.empty:
    st.info("Nothing matches these filters.")
else:
    table = shown.copy()
    table["action"] = table["action"].map(ACTION_LABEL)
    st.dataframe(
        table.rename(
            columns={
                "shipment_id": "Shipment",
                "hub": "Hub",
                "action": "Next action",
                "reason": "Why",
                "failed_attempts": "Failed attempts",
                "last_outcome": "Last outcome",
                "last_attempt": "Last attempt",
                "payment_mode": "Payment",
                "cod_amount": "COD amount",
            }
        ),
        hide_index=True,
        use_container_width=True,
    )

st.caption(
    "%d attempts logged, %d shipments in total. A shipment is retried at most "
    "%d times." % (len(attempts), len(decisions), MAX_ATTEMPTS)
)

with st.expander("Rules used"):
    st.markdown(
        """
        Checked in this order, first match wins:

        1. latest attempt was a delivery -> nothing to do
        2. parcel damaged at any point -> escalate to support
        3. customer refused at any point -> return to seller
        4. outcome we have no rule for -> escalate to support
        5. 3 failed attempts already -> return to seller
        6. anything else -> retry tomorrow
        """
    )
