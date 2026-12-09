# pesit-build-Sanjit-PES2UG23CS531-p1

Failed delivery triage — decides retry / return / escalate for each undelivered shipment, with hub filter.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open **http://localhost:8501**.

## Run it on another machine

Nothing is installed globally and no path is hard coded, so a clone is enough:

```bash
git clone https://github.com/Sanjit2/pesit-build-Sanjit-PES2UG23CS531-p1.git
cd pesit-build-Sanjit-PES2UG23CS531-p1
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Python 3.9 or newer, and the data file comes down with the clone -- there is
nothing to download separately.

The scripts also work from any working directory, because the data file is
found relative to the code rather than relative to where you are standing:

```bash
python /anywhere/pesit-build-Sanjit-PES2UG23CS531-p1/triage.py
```

```python
DATA_FILE = Path(__file__).resolve().parent / "data" / "p1_delivery_attempts.csv"
```

To run it against a different attempts file, either replace
`data/p1_delivery_attempts.csv` or pass your own path:

```python
from clean import load_attempts
from triage import triage

decisions = triage(load_attempts("some/other/attempts.csv"))
```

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
