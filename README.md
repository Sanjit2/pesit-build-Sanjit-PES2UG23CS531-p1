# pesit-build-Sanjit-PES2UG23CS531-p1

Failed delivery triage — decides retry / return / escalate for each undelivered shipment, with hub filter.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open **http://localhost:8501**.

## What it does

Hubs log every delivery attempt. This app reads that log and picks the next
action for every shipment that is not delivered yet:

| Action | When |
|---|---|
| `RETRY_TOMORROW` | customer unreachable or address issue, fewer than 3 failed attempts |
| `RETURN_TO_SELLER` | customer refused, or the 3 retries are used up |
| `ESCALATE_TO_SUPPORT` | parcel damaged, or an outcome we have no rule for |
| `NO_ACTION` | latest attempt was a delivery |

Every row carries the reason for its decision, and the table filters by hub.

## Layout

```
data/p1_delivery_attempts.csv   the attempts log, read with a repo-relative path
clean.py                        load and clean the log       (python clean.py)
triage.py                       the rules, one per shipment  (python triage.py)
app.py                          Streamlit page, display only
EDGE_CASES.md                   the messy rows and the shipments that pin each rule
SUBMIT.md                       how to run, assumptions, what I learned
```

`clean.py` and `triage.py` never import Streamlit, so the logic runs and can be
checked in the terminal on its own.
