# Design decisions

A running log of every design choice we make, newest at the bottom: what we decided,
what else we could have done, and why. Each entry names the step it came from, so it
can be traced to `requirements.md` and the commit that made it. Edge cases in how we
read the sources are listed in detail in [`schema.md`](schema.md) §2; this log covers the
choices behind the pipeline and the design.

| # | Step | Decision | Alternatives considered | Why |
|---|---|---|---|---|
| D1 | Plan | Use the class stack for everything: Python, pandas, psycopg 3, PostgreSQL, FastAPI, Cloud SQL, a Compute Engine VM | Other tools the handout allows (SQLite, MongoDB, Flask, an MCP server) | We want to show what CS345 covered; the professor named Python + FastAPI + Cloud SQL (Nov 30) |
| D2 | Plan | The database lives on hopper01 for Week 2 and moves to Cloud SQL in Week 3 | Only one of them | The same path as Homework 5; only `DATABASE_URL` changes |
| D3 | Plan | No MCP or GraphQL; "rendering" is raw JSON in the browser | An MCP tool for the "use Claude" bonus; a web front end | The professor said to skip MCP and GraphQL and that raw JSON is fine (Nov 30) |
| D4 | 15.1 | Users type a product in the bulletin's own words and a jurisdiction name | Brand names; ZIP codes or addresses | The bulletin lists categories, not brands (Dec 2); Pub 718 says to use reporting codes, not ZIP codes |
| D5 | 15.1 | Food that isn't a beverage, past rates, and brand names are out of scope | Adding more sources | Our two sources don't cover them |
| D6 | 15.1 | An ambiguous name (Oneida, Oswego, New York) returns every match | Pick the county, or the first match | Silently picking one could give a wrong rate |
| D7 | 15.1 | Purchaser-based rules (ST-119.1, ST-120, bottle deposits) are notes, not applied | Ask the user who is buying | The lookup can't know who's buying; the use model is an ordinary off-premises retail sale |
| D8 | 15.2 | The JSON is one file with seven top-level keys, nesting each jurisdiction's rate layers inside it | One file per kind of record; a flat list | One self-describing file is easy to validate and load; nesting keeps a rate's parts together for readers |
| D9 | 15.2 | Rates are JSON numbers, and the printed text is kept beside them | Strings like `"8.375"` | Every rate is a multiple of ⅛, which floating point stores exactly (the script checks); numbers are easier to use |
| D10 | 15.2 | Keep `name_as_printed`, `has_city_exceptions`, and each place's `in_mctd` in the JSON, but not in the database | Store them in the tables too | The JSON is for people tracing data back to the PDF; in the database they'd be derived or repeated data (see `normalization.md`) |
| D11 | 15.3 | Interpret each beverage sentence in a hand-written dictionary keyed by the exact sentence | Parse the sentences with regular expressions or AI | Only 21 sentences; a wording change stops the script instead of silently misreading |
| D12 | 15.3 | Search terms come from the bulletin's own words and examples, plus obvious variants ("sports drink", "non-alcoholic beer") | A large synonym list | Stays traceable to the source; anything else falls to the default rule |
| D13 | 15.3 | One term may belong to several rules ("juice", "coffee", "tea", "beer", "wine"), and a lookup returns all of them | One rule per term | The real answer depends on conditions the user has to check (juice %, heated, alcohol %) |
| D14 | 15.3 | A product with no matching term gets the default rule (taxable), labeled as the default | Return "not found" | The bulletin says most beverages are taxable; saying so is more useful than nothing |
| D15 | 15.3 | Spelling-variant aliases ("Saint Lawrence", "NYC") are stored as data, marked with their origin | Fix spellings in code | Adding a variant is one line of data, and they stay separate from the PDF's own aliases |
| D16 | 15.4 | The reporting code is the primary key of a jurisdiction | A generated ID; the name | It's the state's own identifier, and names repeat |
| D17 | 15.4 | Rates are split into layers: state 4% and MCTD ⅜% live once in `rate_layer`; each place stores only its local rate | Store the combined rate per place | Handles the tiered rates the rubric asks about, with no repeated data |
| D18 | 15.4 | The combined rate is computed by a view (`jurisdiction_rate`), not stored | A `combined_rate` column | It's determined by the local rate and MCTD membership; `verify.sql` checks the view against the printed rate |
| D19 | 15.4 | The printed form of each rate lives once in `rate_notation` | A column on every jurisdiction | The printed text depends on the rate, not the place (BCNF) |
| D20 | 15.4 / 15.7 | MCTD membership is a table of members (`mctd_member`: 7 counties + NYC), not a flag on every row | An `in_mctd` column on `jurisdiction` | A city's membership is its county's, so a per-row flag is a transitive dependency (2NF only). NYC has no county, so it's a member itself. The transform checks every city's `*` matches its county's |
| D21 | 15.4 | A city's county is a foreign key to the same table (`county_code` → `reporting_code`) | A separate county table | A county is a jurisdiction with its own code and rate |
| D22 | 15.4 | New York City has no county; boroughs are aliases | Five borough rows with the same rate | NYC spans five counties and has one city-wide code (8081) |
| D23 | 15.4 | The default rule is a row in `beverage_rule` (rule 0, `is_default`), with a partial unique index allowing only one | A separate table | Lookups return the same columns whichever rule decided |
| D24 | 15.4 | Search terms are rows in `beverage_term` (term, rule_id), stored in lowercase | A list or text column on the rule | 1NF; and one list instead of separate example and term lists avoids a 4NF violation |
| D25 | 15.5 | Reporting codes `varchar(4)`; rates `numeric(5,3)`; flags `boolean` | Integers and floats | Leading zeros (`0021`); exact decimals, as in the Homework 2 DDL |
| D26 | 15.6 | The ER diagram is drawn in Mermaid in `schema.md`, so it renders on GitHub; the Visual Paradigm version is drawn by the team | Visual Paradigm only | Visual Paradigm isn't installed on the machine that wrote the docs; GitHub shows Mermaid directly |
| D27 | 16 | `transform.py` stops with a `ValueError` on anything unexpected instead of guessing or skipping | Log a warning and carry on | A new edition of a source should stop the pipeline, not quietly produce wrong data |
| D28 | 17.1 | The JSON check re-reads the raw PDF and HTML and shares no code with the transform | Re-check the transform's output against the CSVs | Checking against the original catches bugs in both extraction and transformation |
| D29 | 18 | `schema.sql` drops and recreates every table, so running it always starts from empty | `CREATE TABLE IF NOT EXISTS` and deleting rows | A rebuild should give the same result every time, like the books project |
| D30 | 18 | Grant `SELECT` (only) to teammates and `ehar`, on the view as well as the tables, at the end of `schema.sql` | Grant once by hand | Dropping a table throws its grants away, so they have to be re-granted on every rebuild |
| D31 | 18 | Index `lower(name)` and `lower(alias)` (the alias one unique) | No indexes; plain indexes on `name` | Lookups compare lowercase names; a unique `lower(alias)` also stops "brooklyn" and "Brooklyn" both being added |
| D32 | 19 | `load.py` sends rates to psycopg as strings (`"8.375"`) | Send the Python numbers | PostgreSQL then parses them straight into `numeric`, with no float conversion in between |
| D33 | 19 | `mctd_member` and `rate_notation` rows are derived during the load, from the JSON's per-place `in_mctd` and printed rate | Separate keys in the JSON | The JSON stays easy to read row by row; the database stores each fact once |
| D34 | 20 | `verify.sql` prints each check beside its expected value, then raises an exception in a `DO` block if any failed | Print only | People can read the results, and `rebuild.sh` stops when something is wrong |
| D35 | 21 | Lookups try exact matches first and fall back to partial (`LIKE '%…%'`) only when nothing matches exactly | Always partial; always exact | "lemonade" must find the fruit-drink rule, not also "hard lemonade"; "lawrence" should still find St. Lawrence |
| D36 | 21 | The lookup is one SQL query (CTEs for the matching, `CASE` for exempt rates), not several queries joined up in Python | Separate queries per step | One round trip to the database; the logic can be read and tested in psql |
| D37 | 21 | Named placeholders (`%(product)s`) in `lookup.py` | Positional `%s` | The same value is used several times in one query; it's still psycopg's parameter passing, never string joining |
| D38 | 21 | Escape `%` and `_` in user input before a `LIKE` | Pass it through | Typing `%` would otherwise match every row |
| D39 | 21 | `numeric` values are turned into floats before returning | Strings; `Decimal` | `json.dumps` can't handle `Decimal`; every rate is a multiple of ⅛, so the float is exact |
| D40 | 21 | Each function opens its own connection with `connect()`, as in class | A shared connection pool | Matches the class pattern; each lookup still takes about 30–55 ms from campus, well under 500 ms |
| D41 | 22 | `rebuild.sh` also runs `check_json.py` between the transform and the load | Only the steps in the plan | Bad JSON should stop the rebuild before it reaches the database |
| D42 | 22.2 | Scripts pick `.venv/bin/python` or `.venv/Scripts/python`, whichever exists, and set UTF-8 for Python and psql output | Separate Windows scripts | One script for teammates on macOS and in Git Bash on Windows |
| D43 | 22.2 | `.gitattributes` keeps `*.sh` files at LF line endings | Rely on each computer's git settings | Git on Windows can check files out with CRLF endings, and bash then fails on the carriage returns |
