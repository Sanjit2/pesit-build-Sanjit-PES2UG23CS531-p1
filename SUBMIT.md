# SUBMIT

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open **http://localhost:8501**.

The logic also runs without the UI, which is how I checked it:

```bash
python clean.py     # row counts, outcomes and hubs after cleaning
python triage.py    # the full decision table in the terminal
```

## Assumptions I made

The statement gives rules for damaged and refused parcels and a cap of 3
retries. It does not say what to do with everything else, so these are my
calls:

1. **A shipment that has used up its 3 retries goes back to the seller.** No
   damage and no refusal means there is nothing for support to act on, so
   returning it is the cheaper action. `SF2001` has 4 failed attempts and goes
   back.
2. **The latest attempt decides whether a shipment is still open.** `SF1015`
   was refused on 12-02 and delivered on 12-03, so it is closed. `SF2002` was
   delivered on 12-02 but logged unreachable on 12-03, so it is still open and
   gets retried.
3. **Damage outranks refusal.** `SF1017` was refused twice and then came back
   damaged. Damage is a claim someone has to settle, so support gets it.
4. **A refusal anywhere in the history is final**, not just on the latest
   attempt. A customer saying no is a decision, so more rider visits are
   wasted.
5. **Address issues count as retryable**, same as an unreachable customer. The
   statement lists wrong addresses as a failure but gives no rule, and an
   address can be corrected before the next attempt.
6. **An outcome with no rule goes to support.** `SF2006` is
   `LOST_IN_TRANSIT`, which is in the data but not in the statement. Guessing
   a rule for it would be worse than having a human look.
7. **Identical duplicate rows are one attempt.** `SF1001` is logged twice at
   the same timestamp with the same outcome. Counting it twice would spend a
   retry the rider never made.
8. **A blank hub becomes `UNKNOWN_HUB`.** `SF2005` has no hub and is damaged.
   Dropping it would hide a real shipment from the hub filter.
9. **Delivered shipments are hidden by default.** Ops asked for what is not
   delivered yet, so the 10 delivered shipments sit behind a checkbox.
10. **Retries are not scheduled, only recommended.** "Retry tomorrow" is a
    label, the app does not write back to any system.

## One thing the AI got wrong and how I caught it

I asked for the whole thing in one file and the AI gave me a single
`triage.py` that read the CSV, cleaned it and decided actions all together. It
ran and the output looked right, so nothing flagged itself as wrong.

What made me stop was thinking about the discussion round: if a panel member
asks me to change a rule, I need to point at the rule, not scroll past
twenty lines of `fillna` and `drop_duplicates` first. So I split it into
`clean.py` for data fixes and `triage.py` for decisions, and made the rule
engine one function, `decide()`, that takes one shipment's attempts and
returns an action plus a reason.

That split paid off immediately. Once cleaning was on its own I could run
`python clean.py` and compare 60 rows in against 59 out, which is how I found
the duplicated `SF1001` row. In the combined version that row was silently
burning a retry and I had no step that would have shown it to me.

## One bug I hit and how I fixed it

I started the app, got `HTTP 200` from the server and assumed it worked. It
does not follow. Streamlit returns 200 for the page shell before the script
body runs, so a crash inside my code would still have given me 200.

I switched to `streamlit.testing.v1.AppTest`, which actually executes the
script, and hit a real failure straight away: my check read
`df["action"]` and raised `KeyError: 'action'`. The cause was in `app.py` --
it renames columns for display, so by the time the table is rendered the
column is `Next action`, not `action`. The DataFrame I was asserting on was
the rendered one, not the one `triage()` returns.

Fixed by asserting against the displayed names, then driving the real widgets:
switch the hub to `PNQ-HADP` and get 7 open shipments, switch to
`UNKNOWN_HUB` and get `SF2005`, clear every filter and get
"Nothing matches these filters." instead of a traceback. The lesson I took is
that renaming columns in the view makes those names part of a contract, so the
rename belongs in one place and nothing downstream should depend on it.

## What I would do with more time

- **Tests instead of eyeballing.** `decide()` is a pure function, so a dozen
  `pytest` cases over handmade attempt lists would pin every rule, including
  ones the sample data never hits.
- **Use the money.** `cod_amount` and `payment_mode` are loaded but unused. A
  high-value COD parcel is probably worth a 4th attempt or a phone call rather
  than an automatic return.
- **Hub and rider patterns.** If one hub produces most of the address issues,
  that is an address-data problem, not a delivery problem. A per-hub failure
  rate would surface it.
- **Age of the shipment.** A parcel failing for 4 days is more urgent than one
  that failed this morning, and nothing in the current ranking knows that.
- **Export the list.** Ops works from the decisions, so a "download CSV"
  button per hub and action would be the first thing they ask for.
- **Config over constants.** `MAX_ATTEMPTS` is a constant in `triage.py`.
  Operations will want to tune it per hub without a code change.
