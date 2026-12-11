# Project requirements

The full spec for the project, from the *Government Tax Data Curation Pipeline* project plan.

## Goal

Turn New York State's public sales tax publications into a queryable product. We extract tax rates
and food and beverage taxability rules from government PDF and HTML pages, model them as 
JSON, load them into a database, and serve them through an API or MCP tool — so a user can look up the 
sales tax on a food or beverage product in any New York jurisdiction, and see whether it's exempt.

- **Team size:** 3 students
- **Length:** 3 weeks by default (see [Timeline](#timeline))
- **Tools:** our choice — see [Minimum technical requirements](#minimum-technical-requirements)

## Acceptance criteria

- [ ] A front-end web application where you can look up the sales tax rate for a food or beverage product in any New York jurisdiction
  - [ ] **Bonus:** no front end at all — Claude runs the query against our API/MCP
- [ ] It tells you when a product is tax-exempt (sales tax doesn't apply)
- [ ] We interpret the tax law and choose an appropriate JSON format to store it in
- [ ] The data is stored in a database of our choice
- [ ] An API or MCP tool lets you query the tax rate and exemption data
  - [ ] **Bonus:** retrieving a product's tax rate takes under 500 milliseconds

From our use model ([`docs/use-model.md`](docs/use-model.md)):

- [ ] You type a product close to the bulletin's terms ("lemonade", "beer", "milk") and a county, city, or NYC borough, and get the combined rate with its state, local, and MCTD parts
- [ ] Exempt products return 0% and "exempt", with the bulletin sentence that makes them exempt
- [ ] Jurisdiction names match case-insensitively and partially; NYC boroughs and spelling variants ("Saint Lawrence") resolve through aliases; a name that matches more than one place (Oneida, Oswego, New York) returns every match with its reporting code
- [ ] A product that isn't listed gets the bulletin's default ("most beverages … are subject to sales tax"), labeled as the default; brand names, ZIP codes, non-beverage food, and past rates are out of scope
- [ ] Every answer cites its source edition (Publication 718 (2/25), Tax Bulletin ST-65)

## Data sources

| Source | Format | Provides |
|---|---|---|
| [Sales and Use Tax Rates by Jurisdiction (Publication 718)](https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf) | PDF | the sales tax rate in each jurisdiction |
| [Beverages Sold by Food Stores](https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm) | HTML | which food and beverage products are taxable or exempt |

## Pipeline stages and deliverables

| Stage | What we do | Deliverable |
|---|---|---|
| 1. Source | Identify a government site that publishes tax rates or rules | Source document: URL, format, update cadence — [`docs/source.md`](docs/source.md) |
| 2. Extract | Pull the raw data out of the PDF or HTML — by hand, by scraping, or by PDF parsing | Raw dataset (CSV or text) |
| 3. Transform | Design a JSON schema and map the raw data into it | Schema definition + populated JSON file |
| 4. Store | Load the JSON into a database (SQL or NoSQL) | Working database with sample queries |
| 5. Serve | Expose the data through a simple API or MCP tool endpoint | Working endpoint + minimal rendering (a table, webpage, or chat query) |

## Minimum technical requirements

The project is stack-agnostic — the point is understanding the pipeline, not mastering one technology — but every team has to meet these:

| Area | Requirement |
|---|---|
| Extraction | Any method (by hand, a script, or a library), as long as we document the source and handle at least one PDF or one HTML page |
| Data format | Valid, well-formed JSON with a documented schema |
| Storage | Any database, SQL or NoSQL — e.g. SQLite, PostgreSQL, MongoDB, Firebase |
| Serving | Anything that returns the data programmatically — a REST endpoint, GraphQL, or an MCP tool |
| Rendering | A simple, working way to view the data — a webpage, a formatted table, or a chat-style query |

## Timeline

| Week | Focus | Milestone | Stages |
|---|---|---|---|
| 1 | Source + Extract | Sources chosen and approved; raw dataset extracted | 1–2 |
| 2 | Transform + Store | JSON schema finalized; data loaded into the database | 3–4 |
| 3 | Serve + Present | API/MCP endpoint live; final demo and 5-minute presentation | 5 |

**If the schedule changes:**

- **2 weeks** — Weeks 1 and 2 merge, and an in-memory JSON store replaces the database step
- **4 weeks** — either a Week 0 for forming the team and scouting sources, or a Week 4 stretch goal, such as a second data source or a basic front end

### Week 1 plan — Stages 1–2 (due Friday, Dec 4)

Each step is one prompt: *"Execute Week 1 step N."* Every step ends the same way:
the prompt is logged in `prompts.md`, the work is committed and pushed, and the agent
stops and reports what it did before the next step starts.

"Raw" means **exactly as printed**: no unit conversion and no interpretation. That
happens in Stage 3.

- [x] **Step 1 — Set up Python**
  1.1 [x]- Create a `.venv` in the repo (already gitignored) and install `pdfplumber` (reads PDFs) and `beautifulsoup4` (reads HTML)
  1.2 [x]- List both in `requirements.txt` so teammates can run `pip install -r requirements.txt`
  1.3 [x]- Check: both libraries import without errors

- [x] **Step 2 — Download the sources**
  2.1 [x] - Write `extract/download.py`, which saves `data/raw/pub718.pdf` and `data/raw/beverages_sold_by_food_stores.html` from tax.ny.gov
  2.2 [x] - Commit both files, so graders can spot-check against the exact copy we used
  2.3 [x] - Record the download date and each file's SHA-256 checksum in `data/raw/MANIFEST.md` as proof of which edition we used
  2.4 [x] - Check: the PDF opens and its cover shows the edition date

- [x] **Step 3 — Evaluate Publication 718 (Stage 1)**
  3.1 [x]- Inspect the PDF with `ls -la` and `file`, and with pdfplumber: edition,
      page count, column layout, footnotes and symbols, and anything that looks like a tiered or conditional rate
  3.2 [x]- Fill in the Pub 718 section of `docs/source.md`: edition, update cadence, reliability, structure
  3.3 [x]- Check: read the section and see if you agree with it

- [ ] **Step 4 — Evaluate the beverages bulletin (Stage 1)**
  4.1 [x] - Inspect the page with `file` and `head`, then read it: how products are grouped, 
      where it says taxable vs. exempt, and any conditions or exceptions
  4.2 [x]- Fill in the bulletin section of `docs/source.md`
  4.3 [x]- Check: read the section and see that agree with it

- [x] **Step 5 — Extract Publication 718 (Stage 2)**
  5.1 [x] - Write `extract/extract_pub718.py`: pdfplumber reads the table, and pandas builds it into a DataFrame and writes `data/extracted/pub718_rates.csv` (UTF-8, comma-separated, header row, so we can `\copy` it in Week 2)
  5.2 [x] - Planned columns (finalized after step 3): jurisdiction, rate as printed, reporting code, footnote marker
  5.3 [x] - The script only reads from `data/raw/` and never writes there, like `raw/` vs. `clean/` in the books project
  5.4 [x] - Check: the script runs start to finish with no errors

- [x] **Step 6 — Verify the Publication 718 data**
  6.1 [x] - Shell: `wc -l`, `head`, and `file` on the CSV
<!--
  `wc -l` on pub718_rates.csv reports 104 lines, not 86 (85 data rows + 1
  header). That's not a bug — a few "county – except [city]" jurisdiction
  names are quoted multi-line CSV fields (they contain a real newline
  character because the PDF printed the city name on a second line inside
  the same table cell). `wc -l` counts raw newlines, including the ones
  inside those quotes, so it overcounts. Step 6.2's row-count check needs to
  use a CSV-aware tool (e.g. pandas.read_csv(...).shape[0]), not `wc -l`.
-->
  6.2 [x] - pandas: row count matches the PDF, no blanks (`isna()`), no duplicate reporting codes (`duplicated()`), every rate in a plausible range
  6.3 [x] - Manual spot-check: compare 10 random rows to the PDF by hand (graders spot-check data accuracy the same way, and it's 25% of the grade)
  6.4 [x] - Write the results in `docs/extraction.md`; if anything fails, fix step 5 and rerun

- [x] **Step 7 — Extract the beverages bulletin (Stage 2)**
  7.1 [x] - Write `extract/extract_beverages.py`: BeautifulSoup reads the page, and pandas writes `data/extracted/beverages.csv`, one row per product or rule
  7.2 [x] - Planned columns (finalized after step 4): section heading, product, taxable/exempt as stated, conditions, original sentence
  7.3 [x] - Check: the script runs with no errors

- [x] **Step 8 — Verify the beverages data**
  8.1 [x] - Shell: `wc -l`, `head`, and `file` on the CSV
  8.2 [x] - Confirm every product named on the page appears in the CSV, and spot-check rows against the page
  8.3 [x] - Add the results to `docs/extraction.md`

- [x] **Step 9 — Make it repeatable**
  9.1 [x] - Write `extract/run_all.sh`, which runs both extract scripts in order and uses `set -e` to stop at the first error, like `rebuild.sh`
  9.2 [x] - In `docs/extraction.md`: method, tools, how to rerun, and the problems we hit and how we handled them
  9.3 [x] - Add a "Rerun the extraction" section to the README
  9.4 [x] - Check: delete `data/extracted/`, run `run_all.sh`, and confirm the output is identical

- [x] **Step 10 — Fix the Pub 718 city rows**
  10.1 [x] - In `extract/extract_pub718.py`, give each line of a multi-line jurisdiction cell its own row (the next blank-named row in the same column), and split each line's leading `*` into `footnote_marker`
  10.2 [x] - Write the rows in reading order: column 1 top to bottom, then column 2, then column 3
  10.3 [x] - Make the script stop with an error if any row ends up with no name
  10.4 [x] - Check: rerun `run_all.sh` → 85 rows, 0 blank names, `wc -l` = 86, and the rows read `Ogdensburg (city),8,4012,` and `Yonkers (city),8⅞,6511,*`
  10.5 [x] - Harden the safety check: also stop if a name is an empty string, or if a merged cell has city lines left over with no row to give them to

- [ ] **Step 11 — Clean up the beverages text**
  11.1 [x] - Collapse whitespace instead of joining tags with spaces (fixes `Yoo-hoo ®` and `Form ST-120 ,`)
  11.2 [x] - Add the Introduction paragraphs as rule rows (the "most beverages are taxable" default and the definition of a beverage)
  11.3 [x] - Check: rerun `run_all.sh`, and confirm those rows match the page exactly

- [ ] **Step 12 — Correct the docs**
  12.1 [x] - `docs/extraction.md`: explain that the script lost the city names, how we caught it (comparing against word positions), how step 10 fixed it, and redo the Pub 718 check results


### Week 2 plan — Stages 3–4

Same rules as Week 1: one prompt per step, log it in `prompts.md`, commit and push, and stop to report.
Every design choice, with the alternatives and why, is logged in [`docs/decisions.md`](docs/decisions.md).

- [ ] **Step 13 — Set up the class tools**
  13.1 [x] - Add `psycopg[binary]==3.3.6` (psycopg 3, the same version as class, never psycopg2) and `python-dotenv==1.2.4` to `requirements.txt`, and install them into `.venv`
  13.2 [x] - Keep `DATABASE_URL` in `.env.example`, as in class, and show its format: `DATABASE_URL="postgresql://USERNAME:PASSWORD@hopper01.hpc.stlawu.edu:5432/DATABASE_NAME"`. Each of us creates our own `.env` with our own login, and it's never committed
  13.3 [x] - Copy the class `connect.py` into `store/connect.py` (`load_dotenv()`, read `DATABASE_URL`, and the `@contextmanager` `connect()` function), adding the books-project fix of `conn = None` above `try:`. `load_dotenv()` searches upward from the script's folder, so the one `.env` at the repo root works for every script
  13.4 [x] - Check: `import psycopg` works and `psycopg.__version__` prints 3.3.6 (as in class `main.py`), `psql --version` works, and `git check-ignore .env` confirms `.env` is ignored

- [ ] **Step 14 — Create the database and set up access (books Parts 2–3)**
  14.1 [x] - One teammate, the owner, runs `CREATE DATABASE` on hopper01 (named however the professor wants; the books DB used first names in alphabetical order plus a suffix) and confirms the Owner and UTF8 encoding with `\l`. The owner runs every build from now on, because only the owner can drop tables
  14.2 [x] - The owner grants each teammate and the professor (`ehar`) `CONNECT` on the database and `USAGE` on schema `public`. Table privileges come later, at the end of `schema.sql`
  14.3 [x] - Check: each of us connects with `psql` using our own login (on campus or through the VPN), and `connect()` from `store/connect.py` opens and closes a connection; screenshot `\l` and `\dn+`

- [ ] **Step 15 — Design the JSON and the tables, before any code (books Part 5; lectures Nov 9–30)**
  15.1 [x] - Write the use model and requirements first, as must/should lists (Nov 9): the user types a product name close to the bulletin's terms (e.g. "beer", "lemonade", "milk") and a jurisdiction name (county, city, or NYC borough) and gets the combined rate, its state/local/MCTD parts, and whether the product is exempt (Dec 2). Decide what happens when nothing matches (the bulletin's "most beverages are taxable" default, clearly labeled as the default), how names are matched ("Saint Lawrence" → "St. Lawrence", boroughs → New York City), and that brand names ("Miller Lite") are out of scope. Add the result to the acceptance criteria at the top of this file
  15.2 [x] - Write `docs/schema.md`, our documented schema: the structure of `data/processed/ny_sales_tax.json`, with one example object of each kind (nested dicts and lists, like class `json_play.py`), and every field's name, type, whether it's required, and meaning. Planned top-level keys: `sources`; `jurisdictions` (the combined rate split into state, local, and MCTD parts, plus the rate as printed); `aliases` (the 8 "see New York City" rows plus our spelling variants from 15.1); `beverage_rules` (taxable or not, conditions, example products, search terms, and the exact source sentence); `purchase_rules`; and `default_rule`
  15.3 [x] - Record every interpretation decision and edge case: fractions to decimals (`8⅜` → 8.375); layered ("tiered") rates (state 4% + local + MCTD ⅜%, from the PDF's footnote); the 12 "– except" counties and their cities (only Yonkers has a different rate); same names for different places (Oneida, Oswego, New York), so the reporting code identifies a jurisdiction, not its name; the 8 "see New York City" rows become aliases; beverage thresholds (juice %, carbonated or not, alcohol %, heated or served in a cup, consumed on the premises); the default rule for beverages that aren't listed; and buyer-based exemptions
  15.4 [x] - Add the tables to `docs/schema.md`: each table's primary key, foreign keys, types, NULL rules, and CHECK constraints, and why. Planned tables: `source`; `jurisdiction` (PK `reporting_code`; a city's `county_code` references its county, a foreign key to the same table); `jurisdiction_alias`; `beverage_rule`; `beverage_product` (example products and search terms → their rule); and `purchase_rule`
  15.5 [x] - Types, following the textbook DDL from HW2: reporting codes as `varchar` (keeping leading zeros, like ISBNs), rates as `numeric(5,3)` (exact, never floating point), and taxable as `boolean`
  15.6 [ ] - Draw the ER diagram in Visual Paradigm (Nov 9): one entity per table, columns with *Include in primary key* / *Nullable* / *Unique*, crow's-foot cardinalities (0/1/many), identifying relationships as solid lines and non-identifying as dashed, and the `jurisdiction` → `jurisdiction` self-relationship for cities. Save `docs/er-diagram.vpp` and export `docs/er-diagram.png`, and embed the PNG in `docs/schema.md`
  15.7 [x] - Write `docs/normalization.md`, the relational-theory analysis the professor will ask for (Nov 11–30): start from the extracted CSV as one "mega-relation" (like the Nov 18 book-review example), list its functional dependencies (e.g. `reporting_code → name, rate, county_code`; `county_code → county rate`), use attribute closure to prove each table's key ({X}⁺ = all attributes), show the BCNF decomposition step by step (find a violating α → β, split into αβ and α ∪ (R − β)), state why each split is lossless, then check every final table for BCNF and for multivalued dependencies / 4NF (e.g. a rule's example products and its search terms are independent lists, which is why they're rows in `beverage_product`, not two columns of one table)
  15.8 [ ] - Check: read it together and agree on it before any code is written (schema design is 20% of the grade)

- [ ] **Step 16 — Transform (Stage 3, books Part 6)**
  16.1 [x] - Write `transform/transform.py`: pandas reads both CSVs in `data/extracted/`, the script applies the decisions from step 15 to build Python dicts and lists, and it writes `data/processed/ny_sales_tax.json` with `json.dump(..., indent=4, ensure_ascii=False)`, so `8⅜` stays readable UTF-8
  16.2 [x] - Interpret the beverage sentences with a hand-written dictionary keyed by each exact source sentence (taxable or not, conditions, and search terms such as "lemonade", "beer", "milk"); the script raises `ValueError` if a sentence has no interpretation, so a change in the bulletin's wording can't slip through
  16.3 [x] - Add the spelling-variant aliases from 15.1 (e.g. "Saint Lawrence", "Staten Island") as a hand-written dictionary in the script, each pointing at a reporting code
  16.4 [x] - The script also raises `ValueError` if a rate can't be converted, the parts don't add up to the combined rate, a reporting code or product name repeats, or a CSV row goes unused
  16.5 [x] - Print a report like `my_clean.py` did: rows read, records written of each kind, and each decision applied
  16.6 [x] - Check: the script runs, and `python -m json.tool` accepts the output

- [ ] **Step 17 — Verify the JSON**
  17.1 [x] - Automated: all 85 Pub 718 rows are accounted for (77 jurisdictions — 1 state, 57 counties, 19 cities including NYC — plus 8 aliases); state + local + MCTD equals the combined rate for every jurisdiction; every rule keeps its source sentence
  17.2 [ ] - Manual (team): compare 10 jurisdictions and 10 beverage rules in the JSON to the PDF and the bulletin by hand
  17.3 [x] - Add the results, and the problems we hit, to `docs/schema.md`

- [ ] **Step 18 — Create the tables (`store/schema.sql`)**
  18.1 [x] - Write `store/schema.sql` in the books project's order: drop the tables (children first, with `IF EXISTS`), create them with their keys and CHECK constraints, then grant `SELECT` on every table to teammates and `ehar` at the end, because dropping a table throws away its grants
  18.2 [x] - Add an index on each column we search by name (`lower(name)` on `jurisdiction` and `jurisdiction_alias`, `lower(search_term)` on `beverage_product`) — "index it if you search by name a lot" (Nov 9)
  18.3 [x] - The owner runs it: `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/schema.sql`
  18.4 [x] - Check: `\d` on each table shows the keys, types, and indexes from step 15, and `\dp` shows the grants; screenshot `\dp`

- [ ] **Step 19 — Load the JSON (`store/load.py`, psycopg 3)**
  19.1 [x] - Write `store/load.py`: `json.load` the file, then use `with connect() as conn:` and `with conn.cursor() as cur:` to insert each row with `cur.execute(sql, params)` and `%s` placeholders, never by joining strings into SQL (the "BAD!!!!" example from class). At about 150 rows, plain INSERTs are fine, unlike HW2's 34,620
  19.2 [x] - Insert parents first: sources → the state and counties → cities → aliases → beverage rules → beverage products → purchase rules
  19.3 [x] - Before committing, compare each table's `count(*)` with the JSON and raise `ValueError` if any differ, then call `conn.commit()`. `connect()` never commits ("commit, or it never happened"), and any error before the commit closes the connection and rolls everything back, so the load is all-or-nothing, like `load.sql` with `ON_ERROR_STOP`
  19.4 [x] - Check: after running `schema.sql` and then `load.py`, the counts match the JSON

- [ ] **Step 20 — Verify the database (books Part 8)**
  20.1 [ ] - Write `store/verify.sql`: run `ANALYZE`, then print each table's row count; screenshot the counts
  20.2 [ ] - Spot-check the encoding: Yonkers' printed rate displays as `8⅞` (like the books project's accented-title check)
  20.3 [ ] - Spot-check NULLs: `county_code IS NULL` only for the state, the counties, and New York City, and no field contains the text `'NULL'`
  20.4 [ ] - Check: `\d` on each table still matches the design in `docs/schema.md` and the ER diagram

- [ ] **Step 21 — Sample queries**
  21.1 [ ] - Write `store/queries.sql`: (1) a jurisdiction's rate by name (Yonkers); (2) a borough through its alias (Brooklyn → New York City); (3) cities whose rate differs from their county's (a self-join, which should return only Yonkers); (4) the MCTD jurisdictions with their state, local, and MCTD parts; (5) how many jurisdictions have each rate (`GROUP BY`); (6) whether a product is taxable (lemonade vs. milk); (7) the full lookup, the tax rate on a product in a jurisdiction (`CASE` for exempt products, and `LEFT JOIN` + `COALESCE` for the default rule)
  21.2 [ ] - Write `store/lookup.py` in the style of class `get_supplier_info.py`: functions `get_tax(product, jurisdiction)`, `find_jurisdictions(name)`, and `list_beverage_rules()` that use `connect()`, `conn.cursor(row_factory=dict_row)`, and `%s` parameters. Allow partial matches the way the class "study" comment asks: `WHERE lower(name) LIKE %s` with `('%' + name.lower() + '%',)` as the parameter, never pasted into the SQL. Have them **return a list of dicts** (FastAPI turns those into JSON itself in Week 3) and `print(json.dumps(...))` only in the `__main__` block. `numeric` values come back as `Decimal`, which `json.dumps` can't handle (books guide Part 13), so convert them
  21.3 [ ] - Time each lookup (the bonus is under 500 ms) and write the times down for the presentation
  21.4 [ ] - Check: run `queries.sql` with `psql -f` and a few lookups with `lookup.py`, and confirm each answer against the PDF or the bulletin by hand

- [ ] **Step 22 — Make it repeatable (`rebuild.sh`, books Part 9)**
  22.1 [ ] - Write `rebuild.sh` at the repo root: `#!/bin/bash`, `set -e`, `source .env`, then run `extract/run_all.sh`, `transform/transform.py`, `store/schema.sql` (psql with `ON_ERROR_STOP`), `store/load.py`, and `store/verify.sql`; make it executable with `chmod +x`. Like `run_all.sh`, it never downloads the sources again, and only the owner runs it
  22.2 [ ] - Make `run_all.sh` and `rebuild.sh` also work in Git Bash on Windows, where the venv's Python is `.venv/Scripts/python` instead of `.venv/bin/python`
  22.3 [ ] - Check: drop everything, run `./rebuild.sh`, confirm the counts are identical, and time it ("we can rebuild the whole database in N seconds")

- [ ] **Step 23 — Document it (books Part 10)**
  23.1 [ ] - Write `docs/database.md`, our import-process document, using the books outline: overview, environment (server, PostgreSQL version, Python version), database and access (who has which privileges, and how they were granted), schema, transform decisions, loading (commands and order), verification (counts and spot checks), and how to rebuild
  23.2 [ ] - Add an "Issues we ran into" section: every error we hit and how we fixed it
  23.3 [ ] - README: add a "Set up the database" section (`.env`, `store/connect.py`, `./rebuild.sh`), update the repository layout, and tick the JSON and database items in the requirements checklist

### Week 3 plan — Stage 5 and the presentation (due final-exam day)

Same rules as Weeks 1–2: one prompt per step, log it in `prompts.md`, commit and push, and stop to report.
The database lives in two places on purpose: hopper01 (Week 2) and Cloud SQL (Week 3), the same path as Homework 5.
Everything here uses what class covered: FastAPI and uvicorn (Homework 5, Oct 28), Cloud SQL and the
Compute Engine VM (Nov 2–4), `curl` (class `new_supplier.py`), and OpenSSL (Dec 2–7). Per the
professor (Nov 30), we skip MCP and GraphQL, and "minimal rendering" means raw JSON in the browser.

- [ ] **Step 24 — Build the API locally (`serve/app.py`, FastAPI)**
  24.1 [ ] - Add `fastapi` and `uvicorn` to `requirements.txt` (class installed `psycopg fastapi dotenv uvicorn`), pinned like the others, and install them into `.venv`
  24.2 [ ] - Write `serve/app.py` in the style of class `supplier_queries.py`: `app = FastAPI()`, and one `@app.get` per question, each calling a `store/lookup.py` function. REST puts the query criteria in the URL (Nov 30), so they're query parameters: `GET /tax?product=lemonade&jurisdiction=Yonkers`, `GET /jurisdictions?name=lawrence`, and `GET /beverages` (lists every category, so a user can see what to type — the class idea from Dec 2)
  24.3 [ ] - Return the class response shape: `{"status": "success", "count": ..., "data": ...}`, plus the inputs that were searched (like `"filters"` in `new_supplier.py`). Raise `HTTPException(status_code=404)` when no jurisdiction matches and `HTTPException(status_code=500, detail=str(e))` for anything else, as in class
  24.4 [ ] - Run it with `uvicorn serve.app:app --reload` (class used `uvicorn hello:app ...`), and open each URL in the browser to see the raw JSON (our rendering)
  24.5 [ ] - Check: `curl` every endpoint (as in `new_supplier.py`), including a no-match product (default rule), a no-match jurisdiction (404), an alias (Brooklyn), a spelling variant (Saint Lawrence), and an exempt product (milk → 0%)

- [ ] **Step 25 — Verify the API**
  25.1 [ ] - Write `serve/check_api.sh`: `curl` the 7 answers from `store/queries.sql` through the API and compare them to what psql returned; any difference is a bug
  25.2 [ ] - Time each request with `curl -w "%{time_total}\n"` and record whether we meet the under-500 ms bonus
  25.3 [ ] - Try a SQL injection input from class (`':--`) on every parameter, and confirm it's treated as plain text because of the `%s` parameters
  25.4 [ ] - Check: every answer matches the PDF or the bulletin, and every response is valid JSON

- [ ] **Step 26 — Move the database to Cloud SQL (Nov 2–4, the Homework 5 migration)**
  26.1 [ ] - Start the Cloud SQL instance, and check under Billing → Credits that it isn't charging us; stop it after every session
  26.2 [ ] - Authorize SLU's network (Connections → Networking → Public IP → Add a network, `69.6.96.0/19`) and make sure Private IP is on, so the VM can reach it internally
  26.3 [ ] - Create a database for the project and a separate read-only user for the API (Users → Add user account, generated password) — "don't build apps on the admin `postgres` account" (Nov 4). Grant it only `CONNECT`, `USAGE` on `public`, and `SELECT` on our tables
  26.4 [ ] - Copy the data from hopper01 with `pg_dump` and `pg_restore`, as in the Homework 5 migration (or point `DATABASE_URL` at Cloud SQL and run `./rebuild.sh`, which proves the rebuild works anywhere)
  26.5 [ ] - Check: `psql -h <Cloud SQL public IP>` from campus, run `store/verify.sql`, and confirm the counts match hopper01

- [ ] **Step 27 — Deploy the API on the VM (Oct 28, Nov 4)**
  27.1 [ ] - Start the Compute Engine VM and `ssh -i ~/.ssh/gcp user@<external IP>` with our SSH key
  27.2 [ ] - Get the code onto the VM (`git clone` the public repo, or `scp -i ~/.ssh/gcp ... user@IP:` — don't forget the colon), create a venv, and `pip install -r requirements.txt`
  27.3 [ ] - Create the VM's own `.env` with the API user's login and Cloud SQL's **internal** (172.x) IP, never committed
  27.4 [ ] - Run `uvicorn serve.app:app --host 0.0.0.0 --port 8000`, and make sure the firewall rule (VPC network → Firewall, ingress, `tcp:8000`) exists
  27.5 [ ] - Check: from a campus browser, open `http://<external IP>:8000/tax?product=lemonade&jurisdiction=Yonkers` and rerun `serve/check_api.sh` against the VM; stop the VM and Cloud SQL afterward

- [ ] **Step 28 — Security (Dec 2–7)**
  28.1 [ ] - Share the Cloud SQL passwords inside the team without sending them in plain text: each teammate makes an RSA key pair with OpenSSL, and we encrypt the password file *to* them with their **public** key (`openssl pkeyutl -encrypt -pubin`) — never commit the keys or the decrypted file
  28.2 [ ] - Write `docs/security.md` using the CIA triad: confidentiality (`.env` never committed, the public repo, SSH keys, encrypted password sharing, the read-only API user), integrity (the SHA-256 checksums in `data/raw/MANIFEST.md`, `%s` parameters against SQL injection, CHECK constraints), and availability (`rebuild.sh`, and the VM and Cloud SQL being stopped when not in use)
  28.3 [ ] - Check: `git log -p` and a search of the repo show no password, key, or IP-plus-password anywhere

- [ ] **Step 29 — Final documentation (15% of the grade: "clearly documented for a new user")**
  29.1 [ ] - Write `docs/api.md`: every endpoint, its parameters, an example URL, an example response, and its error codes
  29.2 [ ] - README: fill in the Tech stack section, add a quick start (clone → venv → `.env` → `./rebuild.sh` → `uvicorn` → example URL), link every doc, and tick the checklist and acceptance criteria. Say which bonuses we met (under 500 ms) and which we skipped and why (no Claude/MCP, per the professor on Nov 30)
  29.3 [ ] - Finish `prompts.md` so every step's prompt is logged, with what the AI did and what we checked
  29.4 [ ] - Check: a teammate who didn't write the setup follows the README alone on a fresh clone, and we fix wherever they get stuck

- [ ] **Step 30 — Presentation (5 minutes, live demo, non-technical audience)**
  30.1 [ ] - Plan it around one example that flows through all five stages, e.g. "lemonade in Yonkers": the PDF row and bulletin sentence (Source), the CSV rows (Extract), the JSON object with its tiered rate (Transform), the tables and the ER diagram (Store), and the browser showing the answer (Serve)
  30.2 [ ] - Include one slide each on the hardest data problems (the merged "except" cells, the MCTD footnote, NYC aliases) and the FD/BCNF analysis from `docs/normalization.md`, explained without jargon
  30.3 [ ] - Split it so each of us presents a part, and decide who drives the live demo
  30.4 [ ] - Prepare backups: screenshots of every demo URL in case the VM or Wi-Fi fails, and start the VM and Cloud SQL before the presentation
  30.5 [ ] - Check: rehearse with a timer at least twice and stay under 5 minutes; stop the VM and Cloud SQL afterward

**Open questions for the team / professor**

- What should the database be named?
- Is the written schema in `docs/schema.md` enough as the "schema definition," or do they
  want a formal JSON Schema file?
- What goes in the milestone 2 and milestone 3 submissions, and when are they due?
- Is our Cloud SQL free trial or credit still active?
- Does the FD/normalization analysis go in the presentation, a separate write-up, or both?


## Grading rubric

| Criterion | What's evaluated | Weight |
|---|---|---|
| Data accuracy | The extracted data matches the source — it will be spot-checked against the original | 25% |
| Schema design | The JSON structure is logical and consistent, and handles edge cases such as **tiered rates** | 20% |
| Technical implementation | The database loads correctly, and the API/endpoint returns valid data | 25% |
| Documentation | Someone new can follow the source, schema, and setup | 15% |
| Presentation | We can explain the whole pipeline and demo it live in 5 minutes | 15% |

## Learning objectives

- Evaluate a public data source for reliability, structure, and how often it's updated
- Extract and clean unstructured or semi-structured data (PDF or HTML) into structured records
- Design a JSON schema that accurately models real-world tax rules
- Load and query structured data in a database
- Expose data through an API or MCP tool for others to use
- Explain technical work to a non-technical audience

## Skills demonstrated

How the project maps to entry-level data and product roles:

- **Data sourcing and evaluation** — judging public data for reliability and structure
- **Data modeling** — designing schemas for real-world, imperfect data
- **Database fundamentals** — loading and querying structured data
- **API design** — exposing data for downstream use
- **Technical communication** — documenting and presenting technical work to non-experts

## Notes on our printed copy

Handwritten on the spec:

- **"AI"** next to Stage 2, Extract
- **"SQL" circled, with "Cloud SQL"** written under Stage 4, Store
