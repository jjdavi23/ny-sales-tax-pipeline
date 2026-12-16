# Functional dependencies and normalization

We started with one big table holding everything about a place, listed its functional
dependencies (FDs), and split it until every table was in BCNF. Then we did the same for the
beverage rules.

A table is in **BCNF** when the left side of every non-trivial FD is a superkey.

## 1. Places

**R**(code, name, kind, ccode, cname, local, mctd?, state, mctd_rate, combined, printed, sid,
stitle, surl, sedition, ssha)

`code` is the reporting code, `ccode` and `cname` are the county's code and name, `mctd?` is
whether it's in the MCTD, and `sid` is the source's ID. The last four describe the source.

### The FDs

| # | FD | Why |
|---|---|---|
| F1 | code → name, kind, ccode, local, mctd?, sid | Each code is one place |
| F2 | ccode → cname | A county's code gives its name |
| F3 | ∅ → state, mctd_rate | 4% and ⅜% are the same for everyone |
| F4 | local, mctd? → combined | The combined rate is just the parts added up |
| F5 | combined → printed, and printed → combined | 8.875 is always printed as `8⅞` |
| F6 | sid → stitle, surl, sedition, ssha | Each source ID is one document |
| F7 | ccode → mctd? | The MCTD is made of whole counties, so a city is in it if its county is |

These are **not** FDs:

- name → code, because Oneida and Oswego are each a county and a city.
- ccode → local, because Yonkers (4½%) and Mount Vernon (4%) are both in Westchester.
- combined → code, because 52 places have the same 8% rate.

### The key

Find {code}⁺:

1. Start with {code}
2. F1 adds name, kind, ccode, local, mctd?, sid
3. F2 adds cname
4. F3 adds state, mctd_rate
5. F4 adds combined
6. F5 adds printed
7. F6 adds stitle, surl, sedition, ssha

That's all 16 attributes, so **code is a key**.

### Splitting it into BCNF

R isn't in BCNF, because the left sides of F2 through F7 aren't superkeys. For each one, we move
α → β into its own table and take β out of the big one.

| Step | FD | What it repeated | What we did |
|---|---|---|---|
| 1 | F6 | The source's details on all 77 rows | `source` table |
| 2 | F3 | 4% and ⅜% on every row | `rate_layer` table, one row per layer |
| 3 | F5 | `8` on 52 rows | `rate_notation` table |
| 4 | F4 | A total we can calculate | The `jurisdiction_rate` view calculates it |
| 5 | F2 | "Westchester" on 4 city rows | `county_code` is a foreign key to the same table |
| 6 | F7 | Westchester's `*` on all 4 of its cities | `mctd_member` table: 7 counties and New York City |

What's left is **`jurisdiction`**(code, name, kind, ccode, local, sid), and everything in it
depends on the code.

Step 6 is a **transitive dependency**: code → ccode → mctd?. New York City is in the MCTD but has
no county, so it gets its own row in `mctd_member`.

**Every split is lossless.** The column both halves share is a key in one of them, so joining
them gives back exactly the original rows.

**Every FD is still enforced,** by a key, a foreign key or the view.

## 2. Beverage rules

**B**(rule_id, category, taxable, conditions, source_sentence, term, sid, stitle, ...)

- rule_id → category, taxable, conditions, source_sentence, sid
- category → rule_id, and source_sentence → rule_id
- sid → stitle, ...
- term → rule_id is **not** an FD, because "juice" belongs to three rules.

The key is **{rule_id, term}**. But category, taxable and the rest depend on only rule_id, which
is part of the key. That's a partial dependency, so B isn't even in 2NF, and every sentence would
repeat for each of its search terms.

We split it into **`beverage_rule`**(rule_id, category, taxable, ...) and
**`beverage_term`**(term, rule_id). They share rule_id, the key of `beverage_rule`, so the split
is lossless, and both are in BCNF.

### 4NF

A rule could have two separate lists: its example drinks and its search terms. In one table,
(rule_id, example, term), every example would have to be paired with every term. That's a
multivalued dependency, rule_id ↠ example, and it breaks 4NF.

We avoided it by keeping one list, where the examples are the search terms.

## 3. The other two tables

- **`jurisdiction_alias`**: alias → reporting_code, origin. The key is alias.
- **`purchase_rule`**: rule_id → everything else. The key is rule_id, and source_sentence could
  also be one.

## Result

All nine tables are in **BCNF** and **4NF**: `source`, `rate_layer`, `rate_notation`,
`jurisdiction`, `mctd_member`, `jurisdiction_alias`, `beverage_rule`, `beverage_term` and
`purchase_rule`.
