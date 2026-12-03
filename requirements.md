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

- [ ] **Step 3 — Evaluate Publication 718 (Stage 1)**
  - Inspect the PDF with `ls -la` and `file`, and with pdfplumber: edition, page count, column layout, footnotes and symbols, and anything that looks like a tiered or conditional rate
  - Fill in the Pub 718 section of `docs/source.md`: edition, update cadence, reliability, structure
  - Check: we read the section and agree with it

- [ ] **Step 4 — Evaluate the beverages bulletin (Stage 1)**
  - Inspect the page with `file` and `head`, then read it: how products are grouped, where it says taxable vs. exempt, and any conditions or exceptions
  - Fill in the bulletin section of `docs/source.md`
  - Check: we read the section and agree with it

- [ ] **Step 5 — Extract Publication 718 (Stage 2)**
  - Write `extract/extract_pub718.py`: pdfplumber reads the table, and pandas builds it into a DataFrame and writes `data/extracted/pub718_rates.csv` (UTF-8, comma-separated, header row, so we can `\copy` it in Week 2)
  - Planned columns (finalized after step 3): jurisdiction, rate as printed, reporting code, footnote marker
  - The script only reads from `data/raw/` and never writes there, like `raw/` vs. `clean/` in the books project
  - Check: the script runs start to finish with no errors

- [ ] **Step 6 — Verify the Publication 718 data**
  - Shell: `wc -l`, `head`, and `file` on the CSV
  - pandas: row count matches the PDF, no blanks (`isna()`), no duplicate reporting codes (`duplicated()`), every rate in a plausible range
  - Manual spot-check: compare 10 random rows to the PDF by hand (graders spot-check data accuracy the same way, and it's 25% of the grade)
  - Write the results in `docs/extraction.md`; if anything fails, fix step 5 and rerun

- [ ] **Step 7 — Extract the beverages bulletin (Stage 2)**
  - Write `extract/extract_beverages.py`: BeautifulSoup reads the page, and pandas writes `data/extracted/beverages.csv`, one row per product or rule
  - Planned columns (finalized after step 4): section heading, product, taxable/exempt as stated, conditions, original sentence
  - Check: the script runs with no errors

- [ ] **Step 8 — Verify the beverages data**
  - Shell: `wc -l`, `head`, and `file` on the CSV
  - Confirm every product named on the page appears in the CSV, and spot-check rows against the page
  - Add the results to `docs/extraction.md`

- [ ] **Step 9 — Make it repeatable**
  - Write `extract/run_all.sh`, which runs both extract scripts in order and uses `set -e` to stop at the first error, like `rebuild.sh`
  - In `docs/extraction.md`: method, tools, how to rerun, and the problems we hit and how we handled them
  - Add a "Rerun the extraction" section to the README
  - Check: delete `data/extracted/`, run `run_all.sh`, and confirm the output is identical

- [ ] **Step 10 — Package the milestone**
  - Tick Stages 1–2 in the README checklist
  - Settle the open questions below and turn in the CSV(s)

**Open questions for the team / professor**

- The milestone asks for "a CSV of the raw dataset," but there are two sources, so we'll
  end up with two CSVs. Turn in both, or only `pub718_rates.csv`?
- The Week 1 milestone says sources must be "chosen and approved." Do the two sources in
  the spec count as already approved, or do we need sign-off?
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
