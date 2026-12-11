# NY Food & Beverage Sales Tax Pipeline

Look up the sales tax rate for a food or beverage product in any New York jurisdiction, and find out whether the product is tax-exempt.

This repository turns New York State's public tax publications into a queryable API, in five stages:

| Stage | What happens | Output | Folder |
|---|---|---|---|
| 1. Source | Choose and document the government sources | URL, format, update cadence | `docs/source.md` |
| 2. Extract | Pull the raw data out of the PDF and HTML page | Raw dataset (CSV or text) | `extract/`, `data/raw/` |
| 3. Transform | Design a JSON schema and map the raw data into it | Schema + populated JSON file | `transform/`, `data/processed/` |
| 4. Store | Load the JSON into a database | Working database + sample queries | `store/` |
| 5. Serve | Expose the data through an API or MCP tool, with a simple way to view it | Working endpoint + minimal rendering | `serve/` |

## Data sources

| Source | Format | Provides |
|---|---|---|
| [Publication 718 — Sales and Use Tax Rates by Jurisdiction](https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf) | PDF | the combined state and local sales tax rate for each jurisdiction |
| [Tax Bulletin — Beverages Sold by Food Stores](https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm) | HTML | which food and beverage products are taxable or exempt |

Details on each source — reliability, structure, and how often it changes — go in [`docs/source.md`](docs/source.md).

## Requirements checklist

What the finished project has to do. The full spec — including the learning objectives, each stage's deliverable, and the options for a shorter or longer timeline — is in [`requirements.md`](requirements.md).

- [ ] A web front end where you can look up the sales tax rate for a food or beverage product in any New York jurisdiction
  - Bonus: no front end at all — query the API/MCP directly through Claude
- [ ] It tells you when a product is tax-exempt
- [x] The tax law data is interpreted and stored in a documented JSON format ([`docs/schema.md`](docs/schema.md))
- [x] The data is stored in a database ([`docs/database.md`](docs/database.md))
- [ ] An API or MCP tool can query tax rates and exemptions
  - Bonus: a rate lookup takes under 500 ms

## Minimum technical requirements

The project is stack-agnostic — we choose our own tools — but every team has to meet these:

| Area | Requirement |
|---|---|
| Extraction | Any method (by hand, a script, or a library), as long as we document the source and handle at least one PDF or one HTML page |
| Data format | Valid, well-formed JSON with a documented schema |
| Storage | Any database, SQL or NoSQL — e.g. SQLite, PostgreSQL, MongoDB, Firebase |
| Serving | Anything that returns the data programmatically — a REST endpoint, GraphQL, or an MCP tool |
| Rendering | A simple, working way to view the data — a webpage, a formatted table, or a chat-style query |

## Timeline

Three weeks by default:

| Week | Focus | Milestone | Stages |
|---|---|---|---|
| 1 | Source + Extract | Sources chosen and approved; raw dataset extracted | 1–2 |
| 2 | Transform + Store | JSON schema finalized; data loaded into the database | 3–4 |
| 3 | Serve + Present | API/MCP endpoint live; final demo and 5-minute presentation | 5 |

## Grading rubric

| Criterion | What's evaluated | Weight |
|---|---|---|
| Data accuracy | The extracted data matches the source — it will be spot-checked against the original | 25% |
| Schema design | The JSON structure is logical and consistent, and handles edge cases such as **tiered rates** | 20% |
| Technical implementation | The database loads correctly, and the API/endpoint returns valid data | 25% |
| Documentation | Someone new can follow the source, schema, and setup | 15% |
| Presentation | We can explain the whole pipeline and demo it live in 5 minutes | 15% |

Data accuracy is checked against the source documents, so record which edition of each one we used in [`docs/source.md`](docs/source.md).

## Repository layout

```
.
├── README.md          this file
├── requirements.md    the full project spec
├── prompts.md         every AI prompt we used, and what we did with the result
├── .env.example       template for local settings — copy it to .env
├── rebuild.sh         rebuild the whole database from data/raw/ in one command
├── docs/
│   ├── source.md        Stage 1: source evaluation
│   ├── extraction.md    Stage 2: how we extracted and checked the data
│   ├── use-model.md     what users type and get back; must/should requirements
│   ├── schema.md        Stage 3: the JSON, our interpretation decisions, the tables, the ER diagram
│   ├── normalization.md functional dependencies, BCNF and 4NF analysis
│   ├── database.md      Stage 4: environment, access, loading, verification, rebuilding
│   └── decisions.md     every design choice, the alternatives, and why
├── data/
│   ├── raw/           the original PDF and HTML, exactly as downloaded (+ MANIFEST.md)
│   ├── extracted/     the raw CSVs from Stage 2
│   └── processed/     ny_sales_tax.json, from Stage 3
├── extract/           Stage 2: download.py, extract_*.py, run_all.sh
├── transform/         Stage 3: transform.py, check_json.py
├── store/             Stage 4: connect.py, schema.sql, load.py, verify.sql, queries.sql, lookup.py
└── serve/             Stage 5: the FastAPI app (Week 3)
```

## Tech stack

We use what CS345 covered for everything (see [`docs/decisions.md`](docs/decisions.md), D1–D3):

- **Language:** Python 3.11+ (pandas, pdfplumber, Beautiful Soup, psycopg 3)
- **Database:** PostgreSQL — on hopper01 for Week 2, then Cloud SQL for Week 3
- **API:** FastAPI with uvicorn, on a Google Compute Engine VM (Week 3)
- **Front end:** raw JSON in the browser, which the professor said is enough; no MCP or GraphQL

## Getting started

Requires Python 3.11+.

```bash
git clone https://github.com/jjdavi23/ny-sales-tax-pipeline.git
cd ny-sales-tax-pipeline
cp .env.example .env     # then fill in your own values; .env is never committed
```

Then create the virtual environment and install the packages:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows (Git Bash): .venv/Scripts/pip
```

## Set up the database

1. **Get access.** The database is `joe_jacobi_seb_ny` on `hopper01.hpc.stlawu.edu`
   (on campus or through the VPN). The owner grants teammates access; see
   [`docs/database.md`](docs/database.md#database-and-access).
2. **Fill in `.env`** with your own login (never commit it):
   `DATABASE_URL="postgresql://USERNAME:PASSWORD@hopper01.hpc.stlawu.edu:5432/joe_jacobi_seb_ny"`.
   Every script reads it through `store/connect.py`.
3. **Install `psql`** if you don't have it (it comes with PostgreSQL; on Windows the
   installer can install just the command-line tools).
4. **Rebuild** (owner only, since it drops and recreates the tables):

   ```bash
   ./rebuild.sh
   ```

   It extracts, transforms, checks the JSON, creates the tables, loads them, and
   verifies the result, stopping at the first error. It takes about 5–7 seconds.
5. **Try it:**

   ```bash
   psql "$DATABASE_URL" -f store/queries.sql     # sample queries
   .venv/bin/python store/lookup.py              # the lookup the API will use
   ```

## Rerun the extraction

```bash
extract/run_all.sh
```

This downloads nothing new — `extract/run_all.sh` reruns the two Stage 2 scripts (`extract/extract_pub718.py` and `extract/extract_beverages.py`) against the files already in `data/raw/`, and uses `set -e` so it stops at the first error instead of producing a partial result. It regenerates:

- `data/extracted/pub718_rates.csv`
- `data/extracted/beverages.csv`

To fetch a fresh copy of the source files instead (e.g. if NYS publishes a new edition), run `.venv/bin/python extract/download.py` first, then update `data/raw/MANIFEST.md` with the new checksums before rerunning the extraction. See [`docs/extraction.md`](docs/extraction.md) for the full method, tools, and the problems we ran into along the way.

## Working together

- **Pull before you start working:** `git pull`
- **Commit small, with clear messages**, and push often so nobody works from a stale copy
- **Never commit `.env`, passwords, or API keys.** This repository is public. `.gitignore` excludes `.env`, but check `git status` before every commit anyway
- **Log every AI prompt in [`prompts.md`](prompts.md).** We're responsible for understanding everything the AI helped with, so each entry records what we asked, what we used, and what we checked
