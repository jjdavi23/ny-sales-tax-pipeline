# Normalization

We started with two big tables, one for places and one for drinks, and split them until every
table was in 4NF. This is how they became the nine tables in
[schema.sql](../store/schema.sql). Keys are in **bold**.

## 1. The two big tables

`place`(**reporting_code**, name, kind, county_code, county_name, local_rate, in_mctd,
state_rate, mctd_rate, combined_rate, rate_as_printed, source_id, source_title, source_edition)

| reporting_code | name | county_name | state_rate | local_rate | combined_rate | rate_as_printed |
|---|---|---|---|---|---|---|
| 5581 | Westchester | | 4.000 | 4.000 | 8.375 | 8⅜ |
| 5521 | Mount Vernon | Westchester | 4.000 | 4.000 | 8.375 | 8⅜ |
| 6511 | Yonkers | Westchester | 4.000 | 4.500 | 8.875 | 8⅞ |
| 4012 | Ogdensburg | St. Lawrence | 4.000 | 4.000 | 8.000 | 8 |

`beverage`(**rule_id**, category, taxable, conditions, source_sentence, examples,
search_terms, source_id, source_title)

| rule_id | category | examples | search_terms |
|---|---|---|---|
| 1 | Fruit drinks with less than 70% fruit juice | lemonade, cranberry juice cocktail | fruit drink, juice, juice drink, lemonade, cranberry juice cocktail |

What's wrong with them:

- **Repeated facts.** The 4% state rate is on all 77 rows. If it changed, we'd have to fix 77
  rows, and missing one would make the table disagree with itself (an update anomaly).
- **A stored total.** combined_rate is state + local + MCTD, so a stored copy could be wrong.
- **Lists in one cell.** That breaks 1NF, and there's no good way to ask "which rules match
  juice?"

## 2. Splitting place (BCNF)

A table is in BCNF when the left side of every non-trivial functional dependency (FD) is a
superkey.

### The FDs

| # | FD | Why |
|---|---|---|
| F1 | reporting_code → name, kind, county_code, local_rate, in_mctd, source_id | Each code is one place |
| F2 | source_id → source_title, source_edition | Each source ID is one document |
| F3 | ∅ → state_rate, mctd_rate | 4% and ⅜% are the same for everyone |
| F4 | combined_rate → rate_as_printed, and the reverse | 8.875 is always printed as `8⅞` |
| F5 | local_rate, in_mctd → combined_rate | It's just the parts added up |
| F6 | county_code → county_name | A county's code gives its name |
| F7 | county_code → in_mctd, for cities | A city is in the MCTD if its county is |

These are **not** FDs:

- name → reporting_code, because Oneida and Oswego are each a county and a city.
- county_code → local_rate, because Yonkers (4½%) and Mount Vernon (4%) are both in Westchester.

### The key

Find {reporting_code}⁺:

1. F1 adds name, kind, county_code, local_rate, in_mctd, source_id
2. F2 adds source_title, source_edition
3. F3 adds state_rate, mctd_rate
4. F5 adds combined_rate, then F4 adds rate_as_printed
5. F6 adds county_name

That's all 14 columns, so **reporting_code is a key**.

### The splits

The left sides of F2 through F7 aren't superkeys, so place isn't in BCNF. We fixed them one at a
time:

| FD | What it repeated | What we did |
|---|---|---|
| F2 | The source's title on all 77 rows | `source` table |
| F3 | 4% and ⅜% on all 77 rows | `rate_layer` table, 2 rows |
| F4 | `8` next to 8.000 on 52 rows | `rate_notation` table, 11 rows |
| F5 | A total we can calculate | Dropped it. The `jurisdiction_rate` view adds it up |
| F6 | "Westchester" on its 4 cities | Dropped it. county_code is a foreign key to the same table |
| F7 | The MCTD flag on those same 4 cities | `mctd_member` table, 8 rows: 7 counties and New York City |

What's left is `jurisdiction`(**reporting_code**, name, kind, county_code, local_rate,
source_id). Everything in it depends on reporting_code and nothing else, so it's in BCNF.

12 places pay the MCTD rate, but `mctd_member` only needs 8 rows, because the 4 Westchester
cities get it through their county.

**The splits are lossless.** The column two tables share is a key in one of them, so joining them
gives back exactly the rows we started with.

## 3. Splitting beverage (1NF, BCNF, 4NF)

**1NF.** We put one value in each cell. With both lists in the same table, rule 1 becomes
2 examples × 5 terms = 10 rows, and the key is now {rule_id, example, term}.

**BCNF.** rule_id → category, taxable, conditions, source_sentence, source_id, but rule_id is only
part of the key. Those columns moved to `beverage_rule`(**rule_id**, ...), and source_title
is already in `source`. That leaves (rule_id, example, term).

**4NF.** A table is in 4NF when the left side of every non-trivial multivalued dependency is a
superkey. The leftover table has no non-trivial FDs, so it passes BCNF, but it still has a
problem:

- A rule's examples and its search terms are two separate lists, and the table has to pair every
  example with every term.
- That's a multivalued dependency: rule_id ↠ example and rule_id ↠ term.
- rule_id isn't a superkey, so the table isn't in 4NF.

The fix is to split it into (rule_id, example) and (rule_id, term). The example drinks are already
covered by the search terms, so we only kept the second one:
`beverage_term`(**term, rule_id**). Rule 1 is now 5 rows instead of 10. The key is both columns
because one word can match several rules: "juice" has three.

## 4. The final tables

| Table | Key | What's in it |
|---|---|---|
| `source` | source_id | The 2 documents we used |
| `rate_layer` | layer | The state rate and the MCTD rate |
| `rate_notation` | rate | How each rate is printed |
| `jurisdiction` | reporting_code | The 77 places and their local rates |
| `mctd_member` | reporting_code | The 7 counties and New York City that make up the MCTD |
| `jurisdiction_alias` | alias | 10 other names for places, like Brooklyn |
| `beverage_rule` | rule_id | The 22 drink rules |
| `beverage_term` | (term, rule_id) | The 88 search words |
| `purchase_rule` | rule_id | The 4 rules about who's buying |

`jurisdiction_alias` and `purchase_rule` didn't come from a split. They hold facts that never
fit in the two big tables.

**All nine are in BCNF and 4NF.** In each one, every FD starts from a key, and no table holds two
separate lists. The ER diagram is in [schema.md](schema.md#er-diagram).
