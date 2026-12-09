"""Load the delivery attempts log and clean it up.

The raw file has a few things wrong with it that would quietly break the
triage rules, so every fix lives here and nowhere else:

  * outcomes are not written consistently (" customer unreachable" vs
    "CUSTOMER_UNREACHABLE")
  * one row has no hub at all
  * cod_amount is blank on prepaid rows
  * at least one attempt is logged twice, which would eat a retry that the
    rider never actually spent

Pandas only, no Streamlit, so this can be run on its own:

    python clean.py
"""

from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent / "data" / "p1_delivery_attempts.csv"

UNKNOWN_HUB = "UNKNOWN_HUB"
MISSING_OUTCOME = "MISSING_OUTCOME"

DELIVERED = "DELIVERED"
CUSTOMER_UNREACHABLE = "CUSTOMER_UNREACHABLE"
ADDRESS_ISSUE = "ADDRESS_ISSUE"
REFUSED = "REFUSED"
DAMAGED = "DAMAGED"

# The outcomes the problem statement gives us rules for. Anything else is a
# shipment nobody has told us how to handle.
KNOWN_OUTCOMES = {DELIVERED, CUSTOMER_UNREACHABLE, ADDRESS_ISSUE, REFUSED, DAMAGED}


def normalise_outcome(value: object) -> str:
    """`" customer unreachable"` and `"CUSTOMER_UNREACHABLE"` are one outcome."""
    if pd.isna(value):
        return MISSING_OUTCOME
    return str(value).strip().upper().replace(" ", "_").replace("-", "_")


def load_attempts(path: Path = DATA_FILE) -> pd.DataFrame:
    """Return the attempts log, cleaned and sorted oldest attempt first."""
    df = pd.read_csv(path)
    df.columns = [column.strip() for column in df.columns]

    df["shipment_id"] = df["shipment_id"].astype(str).str.strip()
    df["outcome"] = df["outcome"].map(normalise_outcome)

    # A blank hub still has to show up in the hub filter, so give it a name.
    df["hub"] = df["hub"].astype(str).str.strip()
    df["hub"] = df["hub"].replace({"": UNKNOWN_HUB, "nan": UNKNOWN_HUB})

    df["payment_mode"] = df["payment_mode"].astype(str).str.strip().str.upper()
    df["cod_amount"] = pd.to_numeric(df["cod_amount"], errors="coerce").fillna(0)

    # Real timestamps, so "latest attempt" means latest in time and not
    # whichever row happens to sit lower in the file.
    df["attempted_at"] = pd.to_datetime(df["attempted_at"], errors="coerce")

    # The same attempt logged twice must not count as two tries.
    df = df.drop_duplicates(subset=["shipment_id", "attempted_at", "outcome"])

    return df.sort_values(
        ["shipment_id", "attempted_at"], kind="stable"
    ).reset_index(drop=True)


if __name__ == "__main__":
    raw = pd.read_csv(DATA_FILE)
    attempts = load_attempts()

    print("rows in file     :", len(raw))
    print("rows after clean :", len(attempts))
    print("shipments        :", attempts["shipment_id"].nunique())
    print()
    print("outcomes found:")
    print(attempts["outcome"].value_counts().to_string())
    print()
    print("hubs found:")
    print(attempts["hub"].value_counts().to_string())
    print()
    print("unknown outcomes:", sorted(set(attempts["outcome"]) - KNOWN_OUTCOMES))
