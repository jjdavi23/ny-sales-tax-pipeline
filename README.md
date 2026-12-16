# NY Food & Beverage Sales Tax Pipeline

Type in a drink and a place in New York, and get the sales tax rate or find out it's exempt.

We take two documents from the New York State tax department and turn them into an API:

| Stage | What happens | Where |
|---|---|---|
| 1. Source | Pick the state documents and save exact copies | `data/raw/` |
| 2. Extract | Copy the facts out of the PDF and web page into CSVs | `extract/`, `data/extracted/` |
| 3. Transform | Turn the CSVs into one JSON file | `transform/`, `data/processed/` |
| 4. Store | Load the JSON into PostgreSQL | `store/` |
| 5. Serve | Answer questions through an API | `serve/` |

**Our sources:**

- [Publication 718](https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf) (PDF): the sales tax rate in every jurisdiction
- [Tax Bulletin ST-65](https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm) (web page): which beverages are taxable or exempt

## Quick start

You need Python 3.11 or newer, `psql`, and a login for our database on hopper01, which only
works on campus or through the VPN.

On Windows, use Git Bash, type `python` instead of `python3`, and use `.venv/Scripts/`
wherever you see `.venv/bin/`.

**1. Clone the repo**

```bash
git clone https://github.com/jjdavi23/ny-sales-tax-pipeline.git
cd ny-sales-tax-pipeline
```

**2. Install the packages**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**3. Add your database login**

```bash
cp .env.example .env
```

Open `.env` and fill in the `DATABASE_URL` line with your own username and password. The
database name is `joe_jacobi_seb_ny`. If your password has a `/`, `@`, `?` or `#` in it, write it
as `%2F`, `%40`, `%3F` or `%23`. Never commit this file.

**4. Build the database.** Only the owner does this, because it drops and recreates every
table. If you're using our database, skip to step 5.

```bash
./rebuild.sh
```

**5. Start the API**

```bash
.venv/bin/uvicorn serve.app:app --reload
```

**6. Look something up.** Open <http://127.0.0.1:8000/docs> to try each endpoint, or go
straight to <http://127.0.0.1:8000/tax?product=lemonade&jurisdiction=Yonkers>. The `tax_rate`
should be 8.875.

**7. Check that it's right.** With the API still running, open a second terminal:

```bash
serve/check_api.sh
```

It compares the API's answers with the database and should end with "All checks passed".

## Documentation

| File | What's in it |
|---|---|
| [source.md](docs/source.md) | The two state documents and how reliable they are |
| [extraction.md](docs/extraction.md) | How we got the data out and checked it |
| [use-model.md](docs/use-model.md) | What a user types and what they get back |
| [schema.md](docs/schema.md) | The JSON format, the tables and the ER diagram |
| [normalization.md](docs/normalization.md) | Functional dependencies, BCNF and 4NF |
| [database.md](docs/database.md) | Access, loading, checking, Cloud SQL and the VM |
| [api.md](docs/api.md) | Every endpoint, with examples and errors |
| [security.md](docs/security.md) | How we protect passwords and the data |
| [decisions.md](docs/decisions.md) | Our main design choices and why we made them |
| [requirements.md](requirements.md) | The project spec and our plan |
| [prompts.md](prompts.md) | The AI prompts we used |

## Tech stack

| Part | Tools |
|---|---|
| Extract | pdfplumber, Beautiful Soup, pandas |
| Database | PostgreSQL 18 on hopper01 and Cloud SQL, psycopg 3 |
| API | FastAPI and uvicorn |
| Hosting | Google Compute Engine VM and Cloud SQL |

Exact versions are in [requirements.txt](requirements.txt).

**Bonuses:** lookups take less than 500 ms, about 50 to 140 ms on a laptop and 406 to 493 ms on
the VM. We skipped the Claude/MCP bonus because the professor told us to leave MCP out.
