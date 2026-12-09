# Edge cases in the data, and what the app does with them

Every row below is a real shipment in `data/p1_delivery_attempts.csv`. These are
the cases that made me write the code the way I did, so they double as the
checks I use after any change to the rules.

## Part 1 — cleaning (`clean.py`)

| Shipment / row | What the raw file has | What cleaning does | Why it matters |
|---|---|---|---|
| `SF2004` | outcome `" customer unreachable"` — lowercase, leading space | normalised to `CUSTOMER_UNREACHABLE` | otherwise it is a sixth outcome with no rule, and gets escalated by mistake |
| `SF2005` | `hub` is empty | becomes `UNKNOWN_HUB` | an empty hub would disappear from the hub filter, so a damaged parcel goes unseen |
| prepaid rows | `cod_amount` blank | numeric 0 | keeps the column numeric instead of mixed text |
| `SF1001` | logged **twice**, same timestamp and outcome | duplicate dropped, 60 rows to 59 | a double-logged attempt would burn a retry the rider never spent |
| `SF1017` | attempts sit under three different hubs across three days | kept as-is, hub resolved later | a shipment is not pinned to one hub |
| all rows | `attempted_at` is text | parsed to datetime, sorted per shipment | "latest attempt" has to mean latest in time, not lowest in the file |

Verify with `python clean.py`: 60 rows in, 59 out, 36 shipments, 4 hubs
(including `UNKNOWN_HUB`), and `LOST_IN_TRANSIT` reported as an outcome with no
rule.

## Part 2 — decisions (`triage.py`)

| Shipment | History | Decision | Rule that fired |
|---|---|---|---|
| `SF2001` | 4 failed attempts, all customer unreachable | `RETURN_TO_SELLER` | retry limit of 3 exceeded, so no fourth visit |
| `SF1017` | refused, refused, then damaged | `ESCALATE_TO_SUPPORT` | damage is checked before refusal, so damage outranks it |
| `SF2006` | single `LOST_IN_TRANSIT` attempt | `ESCALATE_TO_SUPPORT` | outcome has no rule, a human decides |
| `SF2002` | delivered on 12-02, then unreachable on 12-03 | `RETRY_TOMORROW` | latest attempt decides, so the shipment is still open |
| `SF1015` | refused on 12-02, delivered on 12-03 | `NO_ACTION` | same rule the other way round, the shipment is closed |
| `SF1001` | duplicate unreachable row | `RETRY_TOMORROW`, attempt 1 of 3 | counted once, not twice |
| `SF1004` / `SF1007` | 3 failed attempts, mixed unreachable and address issues | `RETURN_TO_SELLER` | cap counts failed attempts, not failures of one type |
| `SF2005` | damaged, no hub | `ESCALATE_TO_SUPPORT`, hub `UNKNOWN_HUB` | still reachable through the hub filter |

Totals across the file: 12 retry, 5 return to seller, 9 escalate, 10 already
delivered. `python triage.py` prints the table and these counts.

## Ordering of the checks

`decide()` checks in this order, and the first match wins:

1. latest attempt is `DELIVERED` -> `NO_ACTION`
2. `DAMAGED` anywhere in the history -> `ESCALATE_TO_SUPPORT`
3. `REFUSED` anywhere in the history -> `RETURN_TO_SELLER`
4. an outcome with no rule -> `ESCALATE_TO_SUPPORT`
5. failed attempts >= 3 -> `RETURN_TO_SELLER`
6. anything else -> `RETRY_TOMORROW`

Swapping 2 and 3 changes `SF1017` from escalate to return, which is the quickest
way to see that the order itself is the business logic.
