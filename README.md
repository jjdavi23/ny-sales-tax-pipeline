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

- [x] A web front end where you can look up the sales tax rate for a food or beverage product in any New York jurisdiction: the API's raw JSON in a browser, which the professor said is enough (Nov 30)
  - [ ] Bonus: no front end at all — query the API/MCP directly through Claude. **Skipped:** the professor told us to skip MCP (Nov 30), and the API stands on its own without it
- [x] It tells you when a product is tax-exempt: `taxable: false` and a `tax_rate` of 0, with the bulletin's sentence
- [x] The tax law data is interpreted and stored in a documented JSON format ([`docs/schema.md`](docs/schema.md))
- [x] The data is stored in a database ([`docs/database.md`](docs/database.md))
- [x] An API can query tax rates and exemptions ([`docs/api.md`](docs/api.md))
  - [x] Bonus: a rate lookup takes under 500 ms. **Met:** about 50–140 ms on a laptop reading hopper01, and 406–493 ms on the VM reading Cloud SQL, measured by `serve/check_api.sh`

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
│   ├── database.md      Stage 4: environment, access, loading, verification, Cloud SQL, the VM
│   ├── api.md           Stage 5: every endpoint, with example URLs, responses, and errors
│   ├── security.md      the CIA triad: secrets, read-only access, checksums, availability
│   └── decisions.md     every design choice, the alternatives, and why
├── data/
│   ├── raw/           the original PDF and HTML, exactly as downloaded (+ MANIFEST.md)
│   ├── extracted/     the raw CSVs from Stage 2
│   └── processed/     ny_sales_tax.json, from Stage 3
├── extract/           Stage 2: download.py, extract_*.py, run_all.sh
├── transform/         Stage 3: transform.py, check_json.py
├── store/             Stage 4: connect.py, schema.sql, load.py, verify.sql, queries.sql, lookup.py
└── serve/             Stage 5: app.py (the FastAPI app), check_api.sh (compares it with psql)
```

## Documentation

Read in this order to follow the data from the source to the API:

| Document | What's in it |
|---|---|
| [`docs/source.md`](docs/source.md) | Stage 1: the two government sources, how reliable they are, and how often they change |
| [`data/raw/MANIFEST.md`](data/raw/MANIFEST.md) | Which edition of each source we used, with SHA-256 checksums |
| [`docs/extraction.md`](docs/extraction.md) | Stage 2: how we pulled the tables and sentences out of the PDF and HTML, and how we checked them |
| [`docs/use-model.md`](docs/use-model.md) | What a user types and gets back; our must and should requirements |
| [`docs/schema.md`](docs/schema.md) | Stage 3: the JSON format, every interpretation decision (tiered rates, fractions, aliases), the tables, and the ER diagram |
| [`docs/normalization.md`](docs/normalization.md) | Functional dependencies and the BCNF and 4NF analysis |
| [`docs/database.md`](docs/database.md) | Stage 4: the environment, who can access what, loading, verifying, Cloud SQL, and the VM |
| [`docs/api.md`](docs/api.md) | Stage 5: every endpoint, its parameters, example responses, and error codes |
| [`docs/security.md`](docs/security.md) | Keeping secrets out of the public repo, read-only access, data integrity, and availability |
| [`docs/decisions.md`](docs/decisions.md) | Every design choice, the alternatives we considered, and why |
| [`requirements.md`](requirements.md) | The full spec and our step-by-step plan |
| [`prompts.md`](prompts.md) | Every AI prompt we used |

## Tech stack

We use what CS345 covered for everything (see [`docs/decisions.md`](docs/decisions.md), D1–D3):

| Part | What we use | Version |
|---|---|---|
| Language | Python | 3.11 or newer (we used 3.12 on laptops, 3.13 on the VM) |
| Extract | pdfplumber (the PDF), Beautiful Soup (the HTML), pandas (the CSVs) | 0.11.11, 4.15.0, 3.1.2 |
| Database | PostgreSQL: hopper01 in Week 2, Cloud SQL in Week 3 | 18.4 (hopper01), 18.7 (Cloud SQL) |
| Database access | psycopg 3 and python-dotenv (through the class `store/connect.py`); `psql` for SQL files | 3.3.6, 1.2.4; psql 18 |
| API | FastAPI, run by uvicorn | 0.168.0, 0.57.0 |
| Hosting | A Google Compute Engine VM (`e2-micro`, Debian 13) and Cloud SQL | |
| Front end | The API's raw JSON in a browser, which the professor said is enough; no MCP or GraphQL | |
| Security | OpenSSL (RSA keys for sharing passwords), SSH keys for the VM | |

The exact package versions are pinned in [`requirements.txt`](requirements.txt).

## Quick start

From a fresh clone to a working lookup. You need Python 3.11+, `psql`, and a PostgreSQL
database you can log in to (ours is on hopper01, which only answers on campus or through
the VPN).

**1. Clone the repo:**

```bash
git clone https://github.com/jjdavi23/ny-sales-tax-pipeline.git
cd ny-sales-tax-pipeline
```

**2. Make the virtual environment and install the packages:**

```bash
python3 -m venv .venv                              # Windows (Git Bash): python -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows (Git Bash): .venv/Scripts/pip
```

**3. Make your `.env`** and put your own database login in it (it's never committed):

```bash
cp .env.example .env
```

Then edit the `DATABASE_URL` line in `.env`: replace `USERNAME` and `PASSWORD` with your
own hopper01 login, and `DATABASE_NAME` with `joe_jacobi_seb_ny` (our database). If your
password has special characters such as `/`, `@`, `?`, or `#`, write them as `%2F`,
`%40`, `%3F`, or `%23`.

**4. Build the database** (only the database's owner can, because it drops and recreates
the tables; teammates using ours skip this step):

```bash
./rebuild.sh
```

**5. Start the API:**

```bash
.venv/bin/uvicorn serve.app:app --reload            # Windows (Git Bash): .venv/Scripts/uvicorn
```

**6. Look something up** in a browser:
<http://127.0.0.1:8000/tax?product=lemonade&jurisdiction=Yonkers>. The answer is
`tax_rate`: 8.875 (percent). Every endpoint is in [`docs/api.md`](docs/api.md), and
<http://127.0.0.1:8000/docs> has a "Try it out" button for each one.

**7. Check it** (in a second terminal, with the API still running):

```bash
serve/check_api.sh
```

It compares the API's answers with psql's and ends with "All checks passed".

## Set up the database

More detail on steps 3–4 of the quick start.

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
5. **Try it** (the first line loads `.env` into your shell so `psql` can use it):

   ```bash
   set -a && source .env && set +a
   psql "$DATABASE_URL" -f store/queries.sql     # sample queries
   .venv/bin/python store/lookup.py              # the lookups the API uses, timed
   ```

6. **Cloud SQL instead of hopper01:** change `DATABASE_URL` to the Cloud SQL URL (the
   commented line in `.env.example`). Cloud SQL only accepts SLU's network, and its
   passwords are shared encrypted, never in plain text; see
   [`docs/security.md`](docs/security.md#sharing-passwords-inside-the-team-step-281).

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
