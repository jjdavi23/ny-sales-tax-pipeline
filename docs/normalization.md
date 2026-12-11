# Functional dependencies and normalization (Step 15.7)

This is the relational-theory analysis of our data (lectures Nov 11–30): we start from
one wide "mega-relation" holding everything the extracted CSV and the JSON say about a
jurisdiction, list its functional dependencies (FDs), find its key with attribute
closure, and decompose it into BCNF step by step, the same way as the Nov 18
book-review example. Then we do the same for the beverage rules and check every final
table for BCNF and 4NF. The tables we end up with are the ones in
[`schema.md`](schema.md).

**Notation.** α → β means "any two rows that agree on α agree on β". {X}⁺ is the
attribute closure of X: everything X determines using the FDs and Armstrong's axioms
(reflexivity, augmentation, transitivity, plus union and decomposition). X is a superkey
exactly when {X}⁺ contains every attribute. A relation is in **BCNF** when the left side
of every non-trivial FD is a superkey.

## 1. Jurisdictions

### The mega-relation

One row per jurisdiction, with every fact we know about it:

> **R**(reporting_code, name, kind, county_code, county_name, local_rate, in_mctd,
> state_rate, mctd_rate, combined_rate, rate_as_printed, source_id, source_title,
> source_url, source_edition, source_sha256)

Shortened below to R(code, name, kind, ccode, cname, local, mctd?, state, mctd_rate,
combined, printed, sid, stitle, surl, sedition, ssha).

### Its functional dependencies (F)

| # | FD | Why it holds |
|---|---|---|
| F1 | code → name, kind, ccode, local, mctd?, sid | The reporting code identifies one place in Publication 718 |
| F2 | ccode → cname | A county's code determines its name |
| F3 | ∅ → state, mctd_rate | The state rate (4%) and MCTD rate (⅜%) are the same for every row: they're facts about the layer, not the place |
| F4 | local, mctd? → combined | combined = state + local + (mctd_rate if mctd?) |
| F5 | combined → printed **and** printed → combined | The printed text is just how the PDF writes that number (8.875 ↔ `8⅞`) |
| F6 | sid → stitle, surl, sedition, ssha | A source ID names one document |
| F7 | ccode → mctd? | The MCTD is defined by county (NYC plus Dutchess, Nassau, Orange, Putnam, Rockland, Suffolk, and Westchester), so a city is in it exactly when its county is |

**Not** FDs, because the data has counterexamples:

- name → code: "Oneida" and "Oswego" are each a county and a city with different codes.
- ccode → local: Yonkers (4½%) and Mount Vernon (4%) are both in Westchester.
- combined → code: 52 places have the same 8% rate.

### The key

{code}⁺:

1. Start: {code}
2. F1: + name, kind, ccode, local, mctd?, sid
3. F2 (ccode is in): + cname
4. F3 (∅ is in every set): + state, mctd_rate
5. F4 (local, mctd? are in): + combined
6. F5 (combined is in): + printed
7. F6 (sid is in): + stitle, surl, sedition, ssha

{code}⁺ is all 16 attributes, so **code is a key**, and it's the only candidate key that
matters (it's a single attribute, so it's minimal).

### Is R in BCNF? No.

F2, F3, F4, F5, F6, and F7 all have a left side that isn't a superkey (e.g. {ccode}⁺ =
{ccode, cname, mctd?, state, mctd_rate} ≠ all of R). Each one is a redundancy we can
point at in the data: the source's title would repeat on all 77 rows; "Westchester"
would repeat on 4 city rows; the rate 8 and its printed text `8` would repeat on 52 rows. Each
also allows an **update anomaly**: change Westchester's name on one row and the rows
disagree.

### BCNF decomposition

The algorithm (Nov 16–18): find an FD α → β that violates BCNF, split R into
R1 = α ∪ β and R2 = R − (β − α), and repeat. Each split is **lossless**, because the
attributes the two halves share (α) are a key of R1, so joining them back on α can't
create extra rows.

**Step 1 — F6, sid → stitle, surl, sedition, ssha.**
- R1 = **source**(sid, stitle, surl, sedition, ssha). Key: sid.
- R2 = (code, name, kind, ccode, cname, local, mctd?, state, mctd_rate, combined, printed, sid)

**Step 2 — F3, ∅ → state, mctd_rate.**
- R3 = (state, mctd_rate), a relation with a single row. Key: ∅ (it has one row).
- R4 = (code, name, kind, ccode, cname, local, mctd?, combined, printed, sid)
- We store R3 sideways, as one row per layer, **rate_layer**(layer, rate). That's still
  BCNF (layer → rate), and adding a new layer would mean adding a row instead of changing
  a table.

**Step 3 — F5, combined → printed.**
- R5 = **rate_notation**(combined, printed). Keys: combined, and printed (F5 goes both
  ways). 11 rows, one per distinct rate.
- R6 = (code, name, kind, ccode, cname, local, mctd?, combined, sid)

**Step 4 — F4, local, mctd? → combined.**
- R7 = (local, mctd?, combined). Key: (local, mctd?).
- R8 = (code, name, kind, ccode, cname, local, mctd?, sid)
- R7's contents are pure arithmetic (combined = 4 + local + ⅜ if MCTD), so instead of a
  table we compute it: that's the **`jurisdiction_rate` view**. A derived value doesn't
  need to be stored at all.

**Step 5 — F2, ccode → cname.**
- R9 = (ccode, cname). Key: ccode.
- R10 = (code, name, kind, ccode, local, mctd?, sid)
- R9 already exists: a county *is* a jurisdiction, so its name is in R10 under its own
  code. Instead of a separate table, ccode becomes a **foreign key to the same table**
  (`jurisdiction.county_code` → `jurisdiction.reporting_code`), and a self-join gets the
  county's name back.

**Step 6 — F7, ccode → mctd?.**
- R10 still has a transitive dependency: code → ccode → mctd?. A city's MCTD status is
  its county's, so storing it on every city row repeats it (Westchester's `*` on all four
  of its cities), and R10 would only be in 2NF.
- Removing mctd? from city rows doesn't quite work by itself, because New York City is
  in the MCTD but has no county. So we take MCTD membership out of R10 completely and
  record it **once per member**: R11 = **`mctd_member`**(reporting_code), the seven
  counties plus New York City (8 rows, key: reporting_code).
- R12 = **`jurisdiction`**(code, name, kind, ccode, local, sid).
- A place is in the MCTD when it, or its county, is in `mctd_member`; the
  `jurisdiction_rate` view works that out. `transform.py` checks the PDF agrees with
  itself (every city's `*` matches its county's) before anything is loaded.

### Result

| Table | Attributes | Keys | Non-trivial FDs | BCNF? |
|---|---|---|---|---|
| `source` | source_id, title, publisher, url, format, edition, effective_date, downloaded_on, sha256, scope_note | source_id; sha256; url | every attribute depends on a key | yes |
| `rate_layer` | layer, rate, applies_to, source_id | layer | layer → rest | yes |
| `rate_notation` | rate, as_printed | rate; as_printed | rate → as_printed, as_printed → rate | yes |
| `jurisdiction` | reporting_code, name, kind, county_code, local_rate, source_id | reporting_code | reporting_code → rest | yes |
| `mctd_member` | reporting_code | reporting_code | none (one attribute) | yes |
| `jurisdiction_alias` | alias, reporting_code, origin | alias | alias → reporting_code, origin | yes |

The decomposition **preserves every FD**: F1 is checked inside `jurisdiction`, F5 inside
`rate_notation`, F6 inside `source`, F2 by the foreign key, F3 inside `rate_layer`, F4 by the
view's arithmetic (and `verify.sql`), and F7 by `mctd_member` plus the view: membership is
stored once per county, so a city can't disagree with its county.

## 2. Beverage rules

### The mega-relation

> **B**(rule_id, category, taxable, conditions, source_sentence, term, source_id,
> source_title, …)

One row per (rule, search term), e.g. (1, "Fruit drinks …", true, "Less than 70% …",
"fruit drinks, whether …", "lemonade", "tb-st-65", …).

### FDs

| # | FD | Why |
|---|---|---|
| G1 | rule_id → category, taxable, conditions, source_sentence, source_id | A rule is one bulletin sentence |
| G2 | category → rule_id | We named every category uniquely |
| G3 | source_sentence → rule_id | Every sentence is a different rule |
| G4 | source_id → source_title, … | As F6 |

**Not** an FD: term → rule_id. "juice" belongs to three rules (fruit drinks, carbonated
drinks, and 70–100% juice), and "coffee" to two. So the key of B is **{rule_id, term}**:
{rule_id, term}⁺ = everything (G1, then G4), and neither attribute alone determines the
other.

### Normal forms

- B is **not even in 2NF**: G1 makes category, taxable, … depend on rule_id, which is
  only *part* of the key (a partial dependency). Every rule's sentence would repeat once
  per search term (up to 10 times).
- Decompose on G1 → **`beverage_rule`**(rule_id, category, taxable, conditions,
  is_default, source_sentence, source_id) and **`beverage_term`**(term, rule_id).
  Lossless: they share rule_id, the key of `beverage_rule`.
- Decompose on G4 → `source` (already there).
- `beverage_rule`: candidate keys rule_id, category, and source_sentence; every FD's left
  side is one of them → **BCNF**.
- `beverage_term`: all-key (no non-trivial FDs) → **BCNF**.

### 4NF (multivalued dependencies, Nov 30)

The bulletin gives each category two independent lists: its **examples** ("lemonade,
cranberry juice cocktail") and, in our design, its **search terms**. If we had stored
both in one table, (rule_id, example, term), we'd have the MVD
rule_id ↠ example | term, just like the customer's emails and phones in the Nov 30
example. rule_id isn't a key of that table, so it would violate **4NF**, and every
example would have to be paired with every term (5 × 5 = 25 rows for rule 1 instead of 10).

We avoided it by keeping one list: the examples *are* search terms, stored once in
`beverage_term`. Every remaining table has no non-trivial MVDs (or only ones implied by
its key), so every table is in **4NF**.

## 3. Purchase rules

**`purchase_rule`**(rule_id, topic, certificate_form, effect, source_sentence, source_id)

- rule_id → everything (key); source_sentence → rule_id (candidate key).
- topic → ? Nothing: "Purchases for resale" has two different rules.
- certificate_form → topic holds (ST-120 is always about resale), but each form appears
  on only one rule, so certificate_form is unique wherever it isn't null and doesn't cause
  redundancy.
- **BCNF.**

## Summary

| Table | Normal form |
|---|---|
| All nine tables: `source`, `rate_layer`, `rate_notation`, `jurisdiction`, `mctd_member`, `jurisdiction_alias`, `beverage_rule`, `beverage_term`, `purchase_rule` | BCNF and 4NF |
