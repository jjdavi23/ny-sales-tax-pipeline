# Schema

`transform/transform.py` writes `data/processed/ny_sales_tax.json`, and `store/load.py` loads it
into the tables below.

## The JSON file

One object with seven keys:

| Key | What it holds | Count |
|---|---|---|
| `sources` | The two state documents | 2 |
| `rate_layers` | The state rate and the MCTD rate | 2 |
| `jurisdictions` | Every place with its own reporting code | 77 |
| `aliases` | Other names for those places | 10 |
| `beverage_rules` | The bulletin's taxable and exempt categories | 21 |
| `default_rule` | What applies when a drink isn't listed | 1 |
| `purchase_rules` | Rules about who is buying | 4 |

Every object except an alias also has a `source_id` that says which document it came from.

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

| Field | Type | Meaning |
|---|---|---|
| `reporting_code` | 4-digit string | The state's ID for the place. Unique |
| `name` | string | The name without "– except" or "(city)" |
| `name_as_printed` | string | Exactly as the PDF prints it |
| `kind` | string | `state`, `county` or `city` |
| `county_code` | string or null | The county a city is in. Null for the state, counties and New York City |
| `has_city_exceptions` | boolean | True for the 12 "– except" counties |
| `rate` | object | The printed rate, the combined rate, and its parts, in percent |
| `in_mctd` | boolean | True if the PDF marks it with a `*` |

### `beverage_rules` and `default_rule`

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

| Field | Type | Meaning |
|---|---|---|
| `rule_id` | integer | Our number for the rule. The default rule is 0 |
| `category` | string | A short name. Unique |
| `taxable` | boolean | Which of the bulletin's two lists it's in |
| `conditions` | string or null | When the rule applies |
| `search_terms` | list of strings | Lowercase words that find this rule. The default rule doesn't have this field |
| `source_sentence` | string | The bulletin's exact sentence |

### The smaller ones

| Key | Fields |
|---|---|
| `sources` | `source_id`, `title`, `publisher`, `url`, `format` (PDF or HTML), `edition`, `effective_date` (or null), `downloaded_on`, `sha256`, `scope_note` (the bulletin's definition of a beverage, or null) |
| `rate_layers` | `layer` (`state` or `mctd`), `rate` (4 or 0.375), `applies_to` |
| `aliases` | `alias`, `origin` (`Publication 718` or `spelling variant`), `reporting_code` |
| `purchase_rules` | `rule_id`, `topic`, `certificate_form` (or null), `effect`, `source_sentence` |

## How we handled the tricky parts

| Problem | What we did |
|---|---|
| **Tiered rates:** one printed rate is several taxes | Split each rate into 4% state + local + ⅜% MCTD (if it has a `*`) |
| Rates are fractions, like `8⅜` | Convert them to exact decimals and keep the printed version too |
| "– except" counties | The county and each of its cities get their own row, and each city points to its county |
| Oneida city is listed under Madison County | We point it at Madison, because that's where the city is |
| Oneida and Oswego are each a county and a city | Use the reporting code as the ID, never the name |
| "Brooklyn – see New York City" rows have no rate | Store them as aliases of New York City |
| New York City covers five counties | It's a city with no `county_code` |
| One word fits several rules, like "juice" | Return all of them with their conditions |
| A drink isn't listed | Use the default rule: most beverages are taxable |
| Drinks consumed where they're sold | Stored with no search terms, because it's about the sale and not the drink |
| Bottle deposits, exempt buyers and resale | Stored in `purchase_rules` but never applied, because we can't know who is buying |

## The tables

Nine tables and one view. All rates are `numeric(5,3)`, and the exact types are in
`store/schema.sql`.

| Table | Primary key | Foreign keys | Other columns | Rules |
|---|---|---|---|---|
| `source` | `source_id varchar(10)` | | `title`, `publisher`, `url`, `format`, `edition`, `effective_date` (null ok), `downloaded_on`, `sha256`, `scope_note` (null ok) | `format` is PDF or HTML; `sha256` is 64 hex characters and unique |
| `rate_layer` | `layer varchar(5)` | `source_id` | `rate`, `applies_to` | `layer` is state or mctd; `rate` is above 0 |
| `rate_notation` | `rate` | | `as_printed` | `as_printed` is unique |
| `jurisdiction` | `reporting_code varchar(4)` | `county_code` → `jurisdiction` (null ok), `source_id` | `name`, `kind`, `local_rate` | the code is 4 digits; `kind` is state, county or city; `local_rate` is 0 to 5; only a city has a `county_code` |
| `mctd_member` | `reporting_code` | `reporting_code` → `jurisdiction` | | |
| `jurisdiction_alias` | `alias varchar(40)` | `reporting_code` → `jurisdiction` | `origin` | `lower(alias)` is unique; `origin` is Publication 718 or spelling variant |
| `beverage_rule` | `rule_id smallint` | `source_id` | `category`, `taxable`, `conditions` (null ok), `is_default`, `source_sentence` | `category` is unique; only one default rule |
| `beverage_term` | `(term, rule_id)` | `rule_id` → `beverage_rule` | | `term` is lowercase |
| `purchase_rule` | `rule_id smallint` | `source_id` | `topic`, `certificate_form` (null ok), `effect`, `source_sentence` | |

The view **`jurisdiction_rate`** adds state + local + MCTD to get each place's combined rate.

**Why we did it this way:**

- **Codes are text** because some start with zero, like `0021`.
- **Rates are `numeric`** because it's exact, and floats can be slightly off.
- **The combined rate isn't stored** because it can be calculated from its parts.
- **MCTD membership is stored once per county** because a city's depends on its county's.
- **`name_as_printed` and `has_city_exceptions` are only in the JSON** because the database can work
  them out from other columns.
- **There are indexes on `lower(name)` and `lower(alias)`** because that's how we search.

[normalization.md](normalization.md) shows how we got to these tables.

## ER diagram

```mermaid
erDiagram
  SOURCE ||..o{ RATE_LAYER : defines
  SOURCE ||..o{ JURISDICTION : lists
  SOURCE ||..o{ BEVERAGE_RULE : states
  SOURCE ||..o{ PURCHASE_RULE : states
  JURISDICTION |o..o{ JURISDICTION : "county has cities"
  JURISDICTION ||--o| MCTD_MEMBER : "in MCTD"
  JURISDICTION ||..o{ JURISDICTION_ALIAS : "known as"
  BEVERAGE_RULE ||--o{ BEVERAGE_TERM : "searched by"
  SOURCE {
    varchar source_id PK
    varchar title
    varchar url UK
    varchar edition
    date downloaded_on
    char sha256 UK
  }
  RATE_LAYER {
    varchar layer PK "state or mctd"
    numeric rate
    varchar source_id FK
  }
  RATE_NOTATION {
    numeric rate PK
    varchar as_printed UK
  }
  JURISDICTION {
    varchar reporting_code PK
    varchar name
    varchar kind "state, county, city"
    varchar county_code FK "NULL unless city"
    numeric local_rate
    varchar source_id FK
  }
  MCTD_MEMBER {
    varchar reporting_code PK, FK
  }
  JURISDICTION_ALIAS {
    varchar alias PK
    varchar reporting_code FK
    varchar origin
  }
  BEVERAGE_RULE {
    smallint rule_id PK
    varchar category UK
    boolean taxable
    text conditions
    boolean is_default
    text source_sentence
    varchar source_id FK
  }
  BEVERAGE_TERM {
    varchar term PK
    smallint rule_id PK, FK
  }
  PURCHASE_RULE {
    smallint rule_id PK
    varchar topic
    varchar certificate_form
    text effect
    text source_sentence
    varchar source_id FK
  }
```

Solid lines are identifying relationships (the child's key includes the parent's key); dashed lines are non-identifying. `RATE_NOTATION` has no foreign key: the `jurisdiction_rate` view matches it to rates by value.

## Checking the JSON

`transform/check_json.py` reads the original PDF and web page again and compares them with our
JSON. Everything passes:

- All 85 rows of Publication 718 are accounted for: 77 places and 8 aliases.
- Every rate matches the printed fraction, and its parts add up.
- Every city points to a real county with the same MCTD status.
- All 26 rule sentences are in the bulletin word for word.
- Both checksums match the files we downloaded.

**By hand:** to be done by the team. Compare 10 places and 10 beverage rules with the PDF and the
bulletin, and write the results here.
