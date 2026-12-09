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


- [ ] **Step 13 — Set up the class tools**
  13.1 [x] - Add `psycopg[binary]==3.3.6` (psycopg 3, the same version as class, never psycopg2) and `python-dotenv==1.2.4` to `requirements.txt`, and install them into `.venv`
  13.2 [x] - Keep `DATABASE_URL` in `.env.example`, as in class, and show its format: `DATABASE_URL="postgresql://USERNAME:PASSWORD@hopper01.hpc.stlawu.edu:5432/DATABASE_NAME"`. Each of us creates our own `.env` with our own login, and it's never committed
  13.3 [x] - Copy the class `connect.py` into `store/connect.py` (`load_dotenv()`, read `DATABASE_URL`, and the `@contextmanager` `connect()` function), adding the books-project fix of `conn = None` above `try:`. `load_dotenv()` searches upward from the script's folder, so the one `.env` at the repo root works for every script
  13.4 [x] - Check: `import psycopg` works and `psycopg.__version__` prints 3.3.6 (as in class `main.py`), `psql --version` works, and `git check-ignore .env` confirms `.env` is ignored

- [ ] **Step 14 — Create the database and set up access (books Parts 2–3)**
  14.1 [x] - One teammate, the owner, runs `CREATE DATABASE` on hopper01 (named however the professor wants; the books DB used first names in alphabetical order plus a suffix) and confirms the Owner and UTF8 encoding with `\l`. The owner runs every build from now on, because only the owner can drop tables
  14.2 [x] - The owner grants each teammate and the professor (`ehar`) `CONNECT` on the database and `USAGE` on schema `public`. Table privileges come later, at the end of `schema.sql`
  14.3 [x] - Check: each of us connects with `psql` using our own login (on campus or through the VPN), and `connect()` from `store/connect.py` opens and closes a connection; screenshot `\l` and `\dn+`

- [ ] **Step 15 — Design the JSON and the tables, before any code (books Part 5)**
  15.1 [ ] - Write `docs/schema.md`, our documented schema: the structure of `data/processed/ny_sales_tax.json`, 
    with one example object of each kind (nested dicts and lists, like class `json_play.py`), and every field's name,
    type, whether it's required, and meaning. Planned top-level keys: `sources`; `jurisdictions` (the combined rate split
    into state, local, and MCTD parts, plus the rate as printed); `aliases`; `beverage_rules` (taxable or not, conditions, 
    example products, and the exact source sentence); `purchase_rules`; and `default_rule`
- 15.2 [ ] - Record every interpretation decision and edge case: fractions to decimals (`8⅜` → 8.375); layered ("tiered") rates (state 4% + local + MCTD ⅜%, from the PDF's footnote); the 12 "– except" counties and their cities (only Yonkers has a different rate); same names for different places (Oneida, Oswego, New York), so the reporting code identifies a jurisdiction, not its name; the 8 "see New York City" rows become aliases; beverage thresholds (juice %, carbonated or not, alcohol %, heated or served in a cup, consumed on the premises); the default rule for beverages that aren't listed; and buyer-based exemptions
  15.3 [ ] - Add the tables to `docs/schema.md`: each table's primary key, foreign keys, types, NULL rules, and CHECK constraints, and why. Planned tables: `source`; `jurisdiction` (PK `reporting_code`; a city's `county_code` references its county, a foreign key to the same table); `jurisdiction_alias`; `beverage_rule`; `beverage_product` (example products → their rule); and `purchase_rule`
  15.4 [ ] - Types, following the textbook DDL from HW2: reporting codes as `varchar` (keeping leading zeros, like ISBNs), rates as `numeric(5,3)` (exact, never floating point), and taxable as `boolean`
  15.5 [ ] - Check: read it together and agree on it before any code is written (schema design is 20% of the grade)

- [ ] **Step 16 — Transform (Stage 3, books Part 6)**
  16.1 [ ] - Write `transform/transform.py`: pandas reads both CSVs in `data/extracted/`, the script applies the decisions from step 16 to build Python dicts and lists, and it writes `data/processed/ny_sales_tax.json` with `json.dump(..., indent=4, ensure_ascii=False)`, so `8⅜` stays readable UTF-8
  16.2 [ ] - Interpret the beverage sentences with a hand-written dictionary keyed by each exact source sentence; the script raises `ValueError` if a sentence has no interpretation, so a change in the bulletin's wording can't slip through
  16.3 [ ] - The script also raises `ValueError` if a rate can't be converted, the parts don't add up to the combined rate, a reporting code or product name repeats, or a CSV row goes unused
  16.4 [ ] - Print a report like `my_clean.py` did: rows read, records written of each kind, and each decision applied
  16.5 [ ] - Check: the script runs, and `python -m json.tool` accepts the output

- [ ] **Step 17 — Verify the JSON**
  17.1 [ ] - Automated: all 85 Pub 718 rows are accounted for (77 jurisdictions — 1 state, 57 counties, 19 cities including NYC — plus 8 aliases); state + local + MCTD equals the combined rate for every jurisdiction; every rule keeps its source sentence
  17.2 [ ] - Manual (team): compare 10 jurisdictions and 10 beverage rules in the JSON to the PDF and the bulletin by hand
  17.3 [ ] - Add the results, and the problems we hit, to `docs/schema.md`

- [ ] **Step 18 — Create the tables (`store/schema.sql`)**
  18.1 [ ] - Write `store/schema.sql` in the books project's order: drop the tables (children first, with `IF EXISTS`), create them with their keys and CHECK constraints, then grant `SELECT` on every table to teammates and `ehar` at the end, because dropping a table throws away its grants
  18.2 [ ] - The owner runs it: `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/schema.sql`
  18.3 [ ] - Check: `\d` on each table shows the keys and types from step 16, and `\dp` shows the grants; screenshot `\dp`

- [ ] **Step 19 — Load the JSON (`store/load.py`, psycopg 3)**
  19.1 [ ] - Write `store/load.py`: `json.load` the file, then use `with connect() as conn:` and `with conn.cursor() as cur:` to insert each row with `cur.execute(sql, params)` and `%s` placeholders, never by joining strings into SQL (the "BAD!!!!" example from class). At about 150 rows, plain INSERTs are fine, unlike HW2's 34,620
  19.2 [ ] - Insert parents first: sources → the state and counties → cities → aliases → beverage rules → beverage products → purchase rules
  19.3 [ ] - Before committing, compare each table's `count(*)` with the JSON and raise `ValueError` if any differ, then call `conn.commit()`. `connect()` never commits ("commit, or it never happened"), and any error before the commit closes the connection and rolls everything back, so the load is all-or-nothing, like `load.sql` with `ON_ERROR_STOP`
  19.4 [ ] - Check: after running `schema.sql` and then `load.py`, the counts match the JSON

- [ ] **Step 20 — Verify the database (books Part 8)**
  20.1 [ ] - Write `store/verify.sql`: run `ANALYZE`, then print each table's row count; screenshot the counts
  20.2 [ ] - Spot-check the encoding: Yonkers' printed rate displays as `8⅞` (like the books project's accented-title check)
  20.3 [ ] - Spot-check NULLs: `county_code IS NULL` only for the state, the counties, and New York City, and no field contains the text `'NULL'`
  20.4 [ ] - Check: `\d` on each table still matches the design in `docs/schema.md`

- [ ] **Step 21 — Sample queries**
  21.1 [ ] - Write `store/queries.sql`: (1) a jurisdiction's rate by name (Yonkers); (2) a borough through its alias (Brooklyn → New York City); (3) cities whose rate differs from their county's (a self-join, which should return only Yonkers); (4) the MCTD jurisdictions with their state, local, and MCTD parts; (5) how many jurisdictions have each rate (`GROUP BY`); (6) whether a product is taxable (lemonade vs. milk); (7) the full lookup, the tax rate on a product in a jurisdiction (`CASE` for exempt products, and `LEFT JOIN` + `COALESCE` for the default rule)
  21.2 [ ] - Write `store/lookup.py` in the style of class `get_supplier_info.py`: a function `get_tax(product, jurisdiction) -> str` that uses `connect()`, `conn.cursor(row_factory=dict_row)`, and `%s` parameters, and returns `json.dumps` of the result. `numeric` values come back as `Decimal`, which `json.dumps` can't handle (books guide Part 13), so convert them. Time it (the bonus is under 500 ms). Week 3's API will be built around this function
  21.3 [ ] - Check: run `queries.sql` with `psql -f` and a few lookups with `lookup.py`, and confirm each answer against the PDF or the bulletin by hand

- [ ] **Step 23 — Make it repeatable (`rebuild.sh`, books Part 9)**
  22.1 [ ] - Write `rebuild.sh` at the repo root: `#!/bin/bash`, `set -e`, `source .env`, then run `extract/run_all.sh`, `transform/transform.py`, `store/schema.sql` (psql with `ON_ERROR_STOP`), `store/load.py`, and `store/verify.sql`; make it executable with `chmod +x`. Like `run_all.sh`, it never downloads the sources again, and only the owner runs it
  22.2 [ ] - Check: drop everything, run `./rebuild.sh`, confirm the counts are identical, and time it ("we can rebuild the whole database in N seconds")

- [ ] **Step 24 — Document it (books Part 10)**
  23.1 [ ] - Write `docs/database.md`, our import-process document, using the books outline: overview, environment (server, PostgreSQL version, Python version), database and access (who has which privileges, and how they were granted), schema, transform decisions, loading (commands and order), verification (counts and spot checks), and how to rebuild
  23.2 [ ] - Add an "Issues we ran into" section: every error we hit and how we fixed it
  23.3 [ ] - README: add a "Set up the database" section (`.env`, `store/connect.py`, `./rebuild.sh`), update the repository layout, and tick the JSON and database items in the requirements checklist

**Open questions for the team / professor**

- Where should the database live: hopper01, like the books project, or Cloud SQL (the note
  on our printed spec)? Only `DATABASE_URL` changes.
- What should the database be named?
- Is the written schema in `docs/schema.md` enough as the "schema definition," or do they
  want a formal JSON Schema file?
- What goes in the milestone 2 submission, and when is it due?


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
