# Stage 3 — Schema (Step 15)

Deliverable: the documented structure of `data/processed/ny_sales_tax.json`, every
decision we made interpreting the sources, and the database tables the JSON is loaded
into. The use model these are designed for is in [`use-model.md`](use-model.md); the
functional-dependency and normal-form analysis of the tables is in
[`normalization.md`](normalization.md).

- **Produced by:** `transform/transform.py` (reads `data/extracted/*.csv`)
- **Loaded by:** `store/load.py` into the tables created by `store/schema.sql`
- **Encoding:** UTF-8, written with `ensure_ascii=False`, so `8⅞` stays readable

## 1. The JSON file

One object with seven top-level keys:

| Key | Type | What it holds | Count |
|---|---|---|---|
| `sources` | list of objects | The two documents everything came from | 2 |
| `rate_layers` | list of objects | The layers every combined rate is built from (state, MCTD) | 2 |
| `jurisdictions` | list of objects | Every place with its own reporting code: the state, counties, and cities | 77 |
| `aliases` | list of objects | Other names that point at a jurisdiction | 10 |
| `beverage_rules` | list of objects | The bulletin's taxable and nontaxable beverage categories | 21 |
| `default_rule` | object | What applies when a product isn't in any category | 1 |
| `purchase_rules` | list of objects | Rules about who is buying, not what is bought | 4 |

### `sources`

```json
{
    "source_id": "pub718",
    "title": "Publication 718, New York State Sales and Use Tax Rates by Jurisdiction",
    "publisher": "New York State Department of Taxation and Finance",
    "url": "https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf",
    "format": "PDF",
    "edition": "Publication 718 (2/25)",
    "effective_date": "2025-03-01",
    "downloaded_on": "2026-12-03",
    "sha256": "697364430b70f44db8d6a5b89b743afa97d0ebb2daa0d53a728b8c253aa7d127",
    "scope_note": null
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `source_id` | string | yes | Our short ID (`pub718`, `tb-st-65`); every other object points at one |
| `title`, `publisher`, `url` | string | yes | Where the document lives |
| `format` | `"PDF"` or `"HTML"` | yes | |
| `edition` | string | yes | The edition we used, as printed |
| `effective_date` | ISO date or null | no | When the rates took effect (Pub 718 only) |
| `downloaded_on` | ISO date | yes | From `data/raw/MANIFEST.md` |
| `sha256` | 64 hex characters | yes | Checksum of the raw file, proving which edition we used |
| `scope_note` | string or null | no | The bulletin's definition of a "beverage" |

### `rate_layers`

```json
{
    "layer": "mctd",
    "rate": 0.375,
    "applies_to": "Jurisdictions marked * in Publication 718 (the Metropolitan Commuter Transportation District): ...",
    "source_id": "pub718"
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `layer` | `"state"` or `"mctd"` | yes | Which layer |
| `rate` | number (percent) | yes | 4 for the state, 0.375 for the MCTD |
| `applies_to` | string | yes | Where it applies, quoting the PDF's footnote for the MCTD |
| `source_id` | string | yes | |

### `jurisdictions`

```json
{
    "reporting_code": "6511",
    "name": "Yonkers",
    "name_as_printed": "Yonkers (city)",
    "kind": "city",
    "county_code": "5581",
    "has_city_exceptions": false,
    "rate": {
        "as_printed": "8⅞",
        "combined": 8.875,
        "state": 4,
        "local": 4.5,
        "mctd": 0.375
    },
    "in_mctd": true,
    "source_id": "pub718"
}
```

and the county it sits in:

```json
{
    "reporting_code": "5581",
    "name": "Westchester",
    "name_as_printed": "Westchester – except",
    "kind": "county",
    "county_code": null,
    "has_city_exceptions": true,
    "rate": { "as_printed": "8⅜", "combined": 8.375, "state": 4, "local": 4, "mctd": 0.375 },
    "in_mctd": true,
    "source_id": "pub718"
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `reporting_code` | 4-digit string | yes | The state's code for the place; **the unique identifier** (names repeat) |
| `name` | string | yes | Clean name, without "– except" or "(city)" |
| `name_as_printed` | string | yes | Exactly as in the PDF, for tracing back |
| `kind` | `"state"`, `"county"`, `"city"` | yes | |
| `county_code` | 4-digit string or null | no | For a city: the reporting code of the county it's in. Null for the state, counties, and New York City (which spans five counties) |
| `has_city_exceptions` | boolean | yes | True for the 12 "– except" counties |
| `rate.as_printed` | string | yes | The combined rate exactly as printed |
| `rate.combined` | number (percent) | yes | The combined rate a shopper pays |
| `rate.state`, `rate.local`, `rate.mctd` | number (percent) | yes | The layers; they always add up to `combined` |
| `in_mctd` | boolean | yes | Marked `*` in the PDF |
| `source_id` | string | yes | |

### `aliases`

```json
{ "alias": "Brooklyn", "origin": "Publication 718", "reporting_code": "8081" }
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `alias` | string | yes | Another name for a jurisdiction (unique, ignoring case) |
| `origin` | `"Publication 718"` or `"spelling variant"` | yes | A "see New York City" row, or a variant from our use model |
| `reporting_code` | 4-digit string | yes | The jurisdiction it means |

### `beverage_rules`

```json
{
    "rule_id": 1,
    "category": "Fruit drinks with less than 70% fruit juice",
    "taxable": true,
    "conditions": "Less than 70% natural fruit juice, carbonated or not",
    "search_terms": ["fruit drink", "juice", "juice drink", "lemonade", "cranberry juice cocktail"],
    "source_sentence": "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail);",
    "source_id": "tb-st-65"
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `rule_id` | integer ≥ 1 | yes | Our ID, in the bulletin's order |
| `category` | string | yes | Short name for the category (unique) |
| `taxable` | boolean | yes | From which list the bulletin puts it in |
| `conditions` | string or null | no | The threshold or condition, in plain words |
| `search_terms` | list of lowercase strings | yes (may be empty) | What a user might type: the bulletin's own words and examples |
| `source_sentence` | string | yes | The bulletin's sentence, exactly |
| `source_id` | string | yes | |

### `default_rule`

Same fields as a beverage rule, without `search_terms`, and with `rule_id` 0:

```json
{
    "rule_id": 0,
    "category": "Beverages not listed in the bulletin",
    "taxable": true,
    "conditions": "Applies only when no listed rule matches the product",
    "source_sentence": "Most beverages sold by food stores, beverage centers, and similar establishments are subject to sales tax. ...",
    "source_id": "tb-st-65"
}
```

### `purchase_rules`

```json
{
    "rule_id": 2,
    "topic": "Exempt purchasers",
    "certificate_form": "ST-119.1",
    "effect": "Not taxed when an exempt organization gives the seller Form ST-119.1",
    "source_sentence": "Sales of beverages are not taxable if the purchaser is an exempt organization ...",
    "source_id": "tb-st-65"
}
```

| Field | Type | Required | Meaning |
|---|---|---|---|
| `rule_id` | integer ≥ 1 | yes | |
| `topic` | string | yes | The bulletin's section heading |
| `certificate_form` | string or null | no | The form the buyer has to give, if any |
| `effect` | string | yes | What the rule does, in plain words |
| `source_sentence` | string | yes | The paragraph, exactly |
| `source_id` | string | yes | |

## 2. Interpretation decisions and edge cases

| # | Edge case | What we decided | Why |
|---|---|---|---|
| 1 | Rates are printed as Unicode fractions (`8⅜`) | Convert to exact decimals (8.375) with a fixed table of the seven fractions; keep the printed text too | Decimals can be compared and added; the printed text proves we read it right. Any other character stops the script |
| 2 | **Tiered rates**: a printed rate is several taxes added together | Split every combined rate into state (4%) + local + MCTD (⅜% if marked `*`), and store the layers separately; MCTD membership is stored once per county (plus NYC), and the script checks every city's `*` matches its county's | The PDF's footnote says the `*` rates include ⅜% for the MCTD, and the intro says every rate includes the state's |
| 3 | The 12 "– except" counties | The county row gets the county's rate; each city printed under it becomes its own jurisdiction with `county_code` pointing back at the county | Each city has its own reporting code. Only Yonkers (8⅞) differs from its county's rate (Westchester, 8⅜) |
| 4 | Oneida (city) is printed under **Madison** – except | Its `county_code` is Madison's (2511), not Oneida County's | That's where the city is, and it's where the PDF puts it |
| 5 | Names repeat: Oneida and Oswego are each both a county and a city; "New York" is the state, a county, and the city | The reporting code is the key, never the name; lookups by name return every match | Use model M4 |
| 6 | The 8 "see New York City" rows have no rate or code | They become aliases of New York City (8081), not jurisdictions | The five boroughs share one city-wide rate |
| 7 | New York City spans five counties | NYC is a `city` with no `county_code` | No single county to point at |
| 8 | "New York State only" (4%, code 0021) | A jurisdiction of kind `state` with local and MCTD rates of 0 | It's a real reporting code |
| 9 | People type "Saint Lawrence" or "NYC" | Add spelling-variant aliases, marked with their origin | Use model; kept separate from the PDF's own aliases |
| 10 | Beverage conditions are buried in sentences | Interpret each sentence by hand in a dictionary keyed by the exact sentence | Wording changes stop the script instead of slipping through |
| 11 | Thresholds (juice %, carbonated, alcohol %, heated, served in a cup) | Written in `conditions`; we don't try to compute them | A user can't tell us a drink's juice percentage, so we show the condition instead |
| 12 | One word fits several rules ("juice", "coffee", "tea", "wine", "beer") | The same search term may belong to several rules; a lookup returns all of them | Use model: "return the category rule plus its exceptions" |
| 13 | A product isn't listed at all | The bulletin's first sentence ("Most beverages … are subject to sales tax") becomes the default rule, taxable | Use model M5 |
| 14 | "Beverages consumed on the premises" is about the sale, not the product | A rule with no search terms | The lookup assumes an off-premises sale, the bulletin's own scope |
| 15 | Bottle deposits, exempt organizations, resale | Separate `purchase_rules`, shown as notes | They depend on who is buying, which the lookup can't know |
| 16 | The bulletin's definition of a "beverage" | Stored as the bulletin's `scope_note` | It isn't a rule, but every row must be used |
| 17 | JSON numbers and floating point | Rates are written as JSON numbers; every rate is a multiple of ⅛, which binary floating point represents exactly, and the script checks this | In the database they're `numeric(5,3)`, never floats |

The script raises `ValueError` if: a rate has a character it doesn't know; a reporting code
isn't 4 digits or repeats; a city doesn't follow an "– except" county; an "– except"
county has no cities; the layers don't add up to the combined rate; a local rate is
outside 0–5%; a beverage sentence has no interpretation (or an interpretation is never
used); a category, alias, or search term repeats; or any CSV row goes unused.

## 3. The tables

`store/schema.sql` creates nine tables and one view. Every rate is `numeric(5,3)`:
exact, up to 99.999, three decimal places for the eighths.

| Table | Primary key | Foreign keys | Other columns (NULL allowed?) | CHECK / UNIQUE |
|---|---|---|---|---|
| `source` | `source_id varchar(10)` | — | `title`, `publisher`, `url`, `format`, `edition`, `downloaded_on date`, `sha256 char(64)` (not null); `effective_date date`, `scope_note text` (null) | `format IN ('PDF','HTML')`; `sha256` is 64 hex digits and unique |
| `rate_layer` | `layer varchar(5)` | `source_id` → `source` | `rate numeric(5,3)`, `applies_to text` (not null) | `layer IN ('state','mctd')`; `rate > 0` |
| `rate_notation` | `rate numeric(5,3)` | — | `as_printed varchar(6)` (not null) | `as_printed` unique |
| `jurisdiction` | `reporting_code varchar(4)` | `county_code` → `jurisdiction`; `source_id` → `source` | `name varchar(40)`, `kind varchar(6)`, `local_rate numeric(5,3)` (not null); `county_code` (null) | code is 4 digits; `kind IN ('state','county','city')`; `local_rate` between 0 and 5; only a city may have a `county_code` |
| `mctd_member` | `reporting_code varchar(4)` | `reporting_code` → `jurisdiction` | — | |
| `jurisdiction_alias` | `alias varchar(40)` | `reporting_code` → `jurisdiction` | `origin varchar(20)` (not null) | `origin IN ('Publication 718','spelling variant')`; `lower(alias)` unique |
| `beverage_rule` | `rule_id smallint` | `source_id` → `source` | `category varchar(60)`, `taxable boolean`, `is_default boolean`, `source_sentence text` (not null); `conditions text` (null) | `category` unique; only one row may have `is_default` |
| `beverage_term` | `(term, rule_id)` | `rule_id` → `beverage_rule` | — | `term = lower(term)` |
| `purchase_rule` | `rule_id smallint` | `source_id` → `source` | `topic varchar(40)`, `effect text`, `source_sentence text` (not null); `certificate_form varchar(10)` (null) | |

And the view **`jurisdiction_rate`**, which rebuilds the tiered rate for every jurisdiction:
`state_rate` (from `rate_layer`) + `local_rate` + `mctd_rate` (from `rate_layer`, only if the
place or its county is in `mctd_member`) = `combined_rate`, joined to `rate_notation` for
`as_printed`.

**Why these choices**

- **Reporting codes are `varchar(4)`, not integers**, because they have leading zeros
  (`0021`, `0181`), like the ISBNs in Homework 2.
- **Rates are `numeric(5,3)`**, exact decimals. A `float` would store 8.375 exactly but
  other values approximately, and adding floats can drift.
- **The combined rate isn't stored.** It's determined by the local rate and `in_mctd`
  (see `normalization.md`), so storing it would be redundant; the view computes it, and
  `store/verify.sql` checks it against the printed rate.
- **MCTD membership is stored once, in `mctd_member`** (the 7 MCTD counties plus New York
  City), not as a flag on every row. The MCTD is defined by county, so a flag on each city
  would repeat its county's (a transitive dependency; see `normalization.md`). The view
  gives a city its county's membership.
- **`rate_notation` holds the printed form once per rate** (11 rows), because the printed
  text depends on the rate, not on the jurisdiction.
- **`county_code` is a foreign key to the same table**, because a county is itself a
  jurisdiction with its own code and rate.
- **The default rule lives in `beverage_rule` with `is_default = true`** (rule 0), so a
  lookup always returns the same columns whether a listed rule or the default decided it.
  A partial unique index makes sure there's only one default.
- **`has_city_exceptions` and `name_as_printed` aren't stored.** Both can be worked out from
  the other columns (a county has exceptions exactly when some city points at it).
- **Search terms are rows in `beverage_term`**, not a list in one column (1NF), and one
  term may point at several rules.
- **Indexes:** `lower(name)` on `jurisdiction` and `lower(alias)` on `jurisdiction_alias`,
  because lookups search by name ("index it if you search by name a lot", Nov 9).
  `beverage_term`'s primary key starts with `term`, so it's indexed already.

### How the JSON maps onto the tables

| JSON | Table(s) |
|---|---|
| `sources[]` | `source` |
| `rate_layers[]` | `rate_layer` |
| each distinct `jurisdictions[].rate.combined` and its `as_printed` | `rate_notation` |
| `jurisdictions[]` | `jurisdiction` (`rate.local` → `local_rate`) |
| `jurisdictions[]` with `in_mctd` and no `county_code` | `mctd_member` |
| `aliases[]` | `jurisdiction_alias` |
| `beverage_rules[]` and `default_rule` | `beverage_rule` (default: `is_default = true`) |
| `beverage_rules[].search_terms[]` | `beverage_term` |
| `purchase_rules[]` | `purchase_rule` |

## 4. ER diagram

```mermaid
erDiagram
    source ||--o{ rate_layer : "defines"
    source ||--o{ jurisdiction : "lists"
    source ||--o{ beverage_rule : "states"
    source ||--o{ purchase_rule : "states"
    jurisdiction |o--o{ jurisdiction : "county contains city"
    jurisdiction ||--o{ jurisdiction_alias : "also called"
    jurisdiction ||--o| mctd_member : "is in the MCTD"
    beverage_rule ||--o{ beverage_term : "searched by"
    rate_notation |o..o{ jurisdiction : "printed form of combined rate (via view)"

    source {
        varchar source_id PK
        varchar title
        varchar url
        varchar edition
        date effective_date
        char sha256
    }
    rate_layer {
        varchar layer PK
        numeric rate
        varchar source_id FK
    }
    rate_notation {
        numeric rate PK
        varchar as_printed UK
    }
    jurisdiction {
        varchar reporting_code PK
        varchar name
        varchar kind
        varchar county_code FK
        numeric local_rate
        varchar source_id FK
    }
    mctd_member {
        varchar reporting_code PK, FK
    }
    jurisdiction_alias {
        varchar alias PK
        varchar reporting_code FK
        varchar origin
    }
    beverage_rule {
        smallint rule_id PK
        varchar category UK
        boolean taxable
        text conditions
        boolean is_default
        text source_sentence
        varchar source_id FK
    }
    beverage_term {
        varchar term PK
        smallint rule_id PK, FK
    }
    purchase_rule {
        smallint rule_id PK
        varchar topic
        varchar certificate_form
        text effect
        text source_sentence
        varchar source_id FK
    }
```

`beverage_term` → `beverage_rule` and `mctd_member` → `jurisdiction` are **identifying**
relationships (the parent's key is part of the child's key); the others are non-identifying. The dotted `rate_notation` line
isn't a foreign key: the view matches a jurisdiction's computed combined rate to its
printed form.

The class version of this diagram, drawn in Visual Paradigm, goes in
`docs/er-diagram.vpp` / `docs/er-diagram.png` (Step 15.6).

## 5. Verification (Step 17)

### Automated (17.1): `transform/check_json.py`

The check script deliberately doesn't reuse any of `transform.py`'s code. It reads the
raw PDF and HTML in `data/raw/` again and compares the JSON against them, so a bug in
the transform can't hide itself. **Result: all checks passed.**

- **All 85 Publication 718 rows are accounted for:** 77 jurisdictions (1 state, 57
  counties, 19 cities including New York City) plus 8 aliases. Every jurisdiction's
  `*`, printed name, printed rate, and reporting code appear together, verbatim, as one
  row of the PDF's text, and so does every "see New York City" alias.
- **Every rate is read correctly:** each combined rate equals its printed fraction read
  independently with Python's `unicodedata.numeric` (`⅜` → 0.375), and equals state +
  local + MCTD. Each MCTD part is ⅜ exactly when the row is marked `*`.
- **Every city's county exists, is a county, and shares its MCTD status.**
- **Every rule keeps its source sentence:** all 26 sentences (21 beverage rules, the
  default rule, 4 purchase rules) appear verbatim in the bulletin. There are 11 taxable
  and 10 nontaxable beverage rules, as in the bulletin's two lists.
- **Both source checksums match `data/raw/MANIFEST.md`.**
- `python -m json.tool` accepts the file (Step 16.6).

### Manual (17.2)

To be done by the team: compare 10 jurisdictions and 10 beverage rules in the JSON to the
PDF and the bulletin by hand, and record them here.

### Problems we hit

- **Our checker misread the HTML at first.** `get_text(" ")` puts a space at every tag
  boundary, so a link in the middle of a sentence became `Form ST-120 , Resale Certificate .`
  and the resale rule "wasn't found". The JSON was right; the checker now uses
  `get_text()` with no separator (the same lesson as Step 11.1).
- **Keeping MCTD membership on every row would have broken 3NF.** Working through the
  FDs (Step 15.7) showed that a city's `*` is always its county's. We moved membership
  into its own table and added a check that the PDF agrees with itself on this.
