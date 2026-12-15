# Stage 4 — The database (Step 23)

How the NY sales tax data gets from `data/processed/ny_sales_tax.json` into PostgreSQL,
who can use it, how we checked it, and how to rebuild it. The design of the tables is in
[`schema.md`](schema.md), the normal-form analysis in [`normalization.md`](normalization.md),
and every design choice in [`decisions.md`](decisions.md).

## Overview

```
data/raw/ (PDF, HTML)
   │  extract/run_all.sh          Stage 2
   ▼
data/extracted/*.csv
   │  transform/transform.py      Stage 3   (+ transform/check_json.py)
   ▼
data/processed/ny_sales_tax.json
   │  store/schema.sql            create 9 empty tables + 1 view
   │  store/load.py               insert 224 rows, check counts, commit
   │  store/verify.sql            check the result
   ▼
PostgreSQL: joe_jacobi_seb_ny on hopper01
   │  store/queries.sql, store/lookup.py   sample queries and the lookup the API will use
```

`./rebuild.sh` runs the whole chain in about 5–7 seconds.

## Environment

| What | Version / value |
|---|---|
| Server | `hopper01.hpc.stlawu.edu`, port 5432 (on campus or through the VPN) |
| PostgreSQL server | 18.4 |
| psql | 18.x (we used 18.7; on Windows, the PostgreSQL installer's command-line tools only) |
| Python | 3.11 or newer (we used 3.12) |
| Python packages | `requirements.txt`: psycopg 3.3.6, python-dotenv 1.2.4, pandas, pdfplumber, beautifulsoup4 |
| Connection settings | `DATABASE_URL` in `.env` (see `.env.example`); never committed |

Week 3 moves the same database to Cloud SQL (`requirements.md`, Step 26); only
`DATABASE_URL` changes.

## Database and access

- **Database:** `joe_jacobi_seb_ny` (our first names in alphabetical order, plus a
  suffix, like the books project), UTF8 encoding.
- **Owner:** `jjdavi23`. Only the owner can drop and recreate tables, so the owner runs
  every rebuild.

| Who | Privileges | Granted by |
|---|---|---|
| `jjdavi23` (owner) | everything | owning the database |
| `jlaff23`, `sboad24` (teammates), `ehar` (professor) | `CONNECT` on the database, `USAGE` on schema `public` | by hand, once (Step 14) |
| the same three | `SELECT` on all 9 tables and the `jurisdiction_rate` view | the end of `store/schema.sql`, on every rebuild |

The table grants live in `schema.sql` because dropping a table throws its grants away.

## Schema

Nine tables and one view; the full description, with every key, type, and CHECK
constraint and why, is in [`schema.md`](schema.md) §3–4.

| Table | Rows | Holds |
|---|---|---|
| `source` | 2 | Publication 718 and Tax Bulletin ST-65, with their checksums |
| `rate_layer` | 2 | The 4% state rate and the ⅜% MCTD rate |
| `rate_notation` | 11 | How the PDF prints each combined rate (8.875 → `8⅞`) |
| `jurisdiction` | 77 | 1 state, 57 counties, 19 cities, with their local rates |
| `mctd_member` | 8 | The 7 MCTD counties and New York City |
| `jurisdiction_alias` | 10 | The 8 "see New York City" names, plus "Saint Lawrence" and "NYC" |
| `beverage_rule` | 22 | 21 categories from the bulletin, plus the default rule |
| `beverage_term` | 88 | What a user might type for each category |
| `purchase_rule` | 4 | Bottle deposits, exempt organizations, resale |
| **view** `jurisdiction_rate` | 77 | Each jurisdiction's tiered rate rebuilt: state + local + MCTD = combined |

## Transform decisions

The 17 decisions made while turning the sources into JSON (fractions, tiered rates,
"– except" counties, aliases, beverage interpretations, the default rule, and more)
are listed in [`schema.md`](schema.md) §2. The design choices behind the pipeline are in
[`decisions.md`](decisions.md).

## Loading

From the repo root, as the owner, in this order (this is what `rebuild.sh` does):

```bash
extract/run_all.sh                                            # CSVs from the raw files
.venv/bin/python transform/transform.py                       # JSON
.venv/bin/python transform/check_json.py                      # JSON vs. the raw files
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/schema.sql   # empty tables
.venv/bin/python store/load.py                                # load + count check + commit
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/verify.sql   # checks
```

(On Windows, in Git Bash, use `.venv/Scripts/python` instead of `.venv/bin/python`.)

`load.py` inserts parents before children: sources → rate layers → rate notation → the
state and counties → cities → MCTD members → aliases → beverage rules → search terms →
purchase rules. Every value is sent as a `%s` parameter. Before committing, it compares
every table's `count(*)` with the JSON and raises `ValueError` if any differ. Because
`connect()` never commits by itself, any error closes the connection and rolls the whole
load back. We tested this by running `load.py` a second time on a loaded database: it
stopped at the first duplicate key, and every count stayed the same.

## Verification

### `store/verify.sql` (Step 20) — all checks pass

| Check | Expected | Result |
|---|---|---|
| Row counts | 2, 2, 11, 77, 8, 10, 22, 88, 4 | same |
| Encoding: Yonkers' printed rate | `8⅞` | `8⅞` |
| Jurisdictions by kind | 1 state, 57 counties, 19 cities | same |
| Cities with no county, other than New York City | 0 | 0 |
| Fields holding the text `'NULL'` | 0 | 0 |
| Jurisdictions in the MCTD | 12 (7 counties, 4 Westchester cities, NYC) | 12 |
| Combined rates with no printed form | 0 | 0 |
| Default rules | exactly 1, taxable | 1, taxable |
| Listed rules with no search terms | only "consumed on the premises" | same |

The script ends with a `DO` block that raises an exception if any of these is wrong, so
`rebuild.sh` stops.

### `store/queries.sql` (Step 21) — every answer checked against the sources

| Query | Database answer | Checked against |
|---|---|---|
| 1. Yonkers' rate | 8.875 = 4 + 4.5 + 0.375, printed `8⅞` | PDF: `*Yonkers (city) 8⅞ 6511` |
| 2. Brooklyn (alias) | New York City, 8081, 8.875 | PDF: `*Brooklyn – see New York City`, `*New York City 8⅞ 8081` |
| 3. Cities whose rate differs from their county's | only Yonkers (8.875 vs. Westchester 8.375) | PDF: every other city's rate equals its county's |
| 4. MCTD jurisdictions | 12, from Dutchess/Orange 8⅛ to NYC/Yonkers 8⅞ | PDF: the 12 rows marked `*` that have a rate |
| 5. Jurisdictions per rate | 52 at 8%, 5 at 7%, 5 at 8¾%, 6 at 8⅜%, … | PDF, counted by hand: 7% = Saratoga, Saratoga Springs, Warren, Glens Falls, Washington |
| 6. lemonade vs. milk | lemonade taxable (fruit drink under 70% juice); milk exempt (dairy) | Bulletin's taxable and nontaxable lists |
| 7a. lemonade in Yonkers | taxable, 8.875 | Queries 1 and 6 |
| 7b. milk in St. Lawrence | exempt, 0 | PDF: St. Lawrence 8; bulletin: dairy nontaxable |
| 7c. Miller Lite in Albany | default rule, taxable, 8 | Bulletin: "Most beverages … are subject to sales tax"; PDF: Albany 8 |

### `store/lookup.py` (Step 21) — the use-model examples

All seven examples from [`use-model.md`](use-model.md) give the expected answers. Each
call (opening a connection to hopper01 from campus, running the query, and closing it)
took **31–54 ms**, well under the 500 ms bonus target.

| Call | Answer |
|---|---|
| `get_tax("lemonade", "Yonkers")` | fruit drink, taxable, 8.875% |
| `get_tax("milk", "St. Lawrence")` | dairy, exempt, 0% |
| `get_tax("cola", "Brooklyn")` | New York City, carbonated, taxable, 8.875% |
| `get_tax("lemonade", "Saint Lawrence")` | St. Lawrence (through the alias), taxable, 8% |
| `get_tax("juice", "Albany")` | 3 rules: under 70% juice taxable 8%, carbonated taxable 8%, 70–100% juice exempt 0% |
| `get_tax("Miller Lite", "Albany")` | the default rule, taxable, 8% |
| `get_tax("lemonade", "Oneida")` | 2 places: Oneida city (2541) 8%, Oneida County (3010) 8.75% |

### `serve/check_api.sh` (Step 25) — the API gives the same answers as psql

With the API running (`.venv/bin/uvicorn serve.app:app --reload`), `serve/check_api.sh`
asks psql and the API each question from `store/queries.sql` and compares the answers
line by line. All 10 checks pass, including every one of the 77 jurisdictions' rate
layers (check 5a), which the script gets by asking the API about each jurisdiction by
name. The script exits with an error if any answer differs or the API isn't running. We
also pointed it at a fake API serving wrong data, and it failed, as it should.

**Against the sources (Step 25.4).** We also compared the API's answers directly with
the extracted sources, skipping the database:

- **Jurisdictions:** all 77 rated jurisdictions in the PDF come back with the same
  printed rate and MCTD marker.
- **Aliases:** all 8 "see New York City" rows lead to New York City (8081).
- **Beverage rules:** all 22 rules' sentences appear word for word in the bulletin, with
  the bulletin's taxable or nontaxable label.
- **JSON:** every kind of response (200, 400, 404, 422) is valid JSON.

**SQL injection (Step 25.3).** The script also sends five attack inputs to every
parameter: the one from class (`':--`), `' OR '1'='1`, `'; DROP TABLE jurisdiction; --`,
and LIKE's wildcards `%` and `_`. Each one is treated as plain text that matches nothing:

- **As a product:** it gets the default rule.
- **As a place name:** it gets 404.
- **Afterwards:** the tables still hold 77 jurisdictions and 22 rules.

That's because every input reaches the database as a `%s` parameter, and
`store/lookup.py` escapes `%` and `_` before using them in `LIKE`.

**Timing (Step 25.2).** We timed every request with `curl -w "%{time_total}"`. Each
request opens its own connection to hopper01, runs the query, and closes it. Over 4 runs
of the script from campus plus 60 repeats of one lookup (96 requests), 95 took
**44–65 ms**, well under the 500 ms bonus target. That's about the same as calling
`store/lookup.py` directly (31–54 ms, above), so FastAPI adds very little on top of the
database lookup.

One request ("juice" in Albany) took 1053 ms once. The same request took 44–65 ms in all
60 repeats. That's almost exactly one extra second, which looks like a single dropped
network packet to hopper01 being resent, not our code. A slow network can still cost us
the bonus during the demo.

## Cloud SQL and the VM (Steps 26–27)

**Cloud SQL (Step 26).** The database was copied from hopper01 to Cloud SQL (PostgreSQL 18)
with `pg_dump --format=custom` and `pg_restore --no-owner --no-privileges
--single-transaction`. `store/verify.sql` prints the same output on both servers, and a
fingerprint (`md5` of every row) of all 9 tables and the view is identical.

**The `tax_api` user.** The API logs in as `tax_api`, never as the admin user `postgres`.
Cloud SQL gives every user made on the console's Users page the `cloudsqlsuperuser` role,
which lets it create databases, roles, and tables. So, as `postgres`, we ran:

```sql
REVOKE cloudsqlsuperuser FROM tax_api;
ALTER ROLE tax_api NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE joe_jacobi_seb_ny FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE joe_jacobi_seb_ny TO tax_api;
GRANT USAGE ON SCHEMA public TO tax_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO tax_api;  -- after the restore
```

Logged in as `tax_api`, every change was refused: `CREATE TABLE`, `CREATE TEMP TABLE`,
`INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `DROP TABLE`, `DROP VIEW`, `CREATE ROLE`,
`CREATE DATABASE`, and `GRANT`. Only reading works.

**Who can reach Cloud SQL.** Only SLU's network (`69.6.96.0/19`, an authorized network
on the public IP) and our VM (over the private IP, inside Google's network). The
passwords live only in each person's `.env` and in the VM's `.env`, never in the repo.

**The VM (Step 27).** An `e2-micro` Compute Engine VM running Debian 13 and Python 3.13.
It has the repo cloned, a venv with `requirements.txt`, and its own `.env` (mode 600,
git-ignored). That `.env` holds only `tax_api`'s login and Cloud SQL's **private** IP.
The firewall rule `port8000` lets requests reach port 8000.

To start the API after the VM boots (it doesn't start by itself), log in with
`ssh -i ~/.ssh/gcp jjdavi23@<external IP>` and run:

```bash
cd ~/ny-sales-tax-pipeline && nohup .venv/bin/uvicorn serve.app:app --host 0.0.0.0 --port 8000 > ~/uvicorn.log 2>&1 &
```

`nohup` keeps it running after you log out. To stop it, run `pkill -f "[u]vicorn serve.app"`.
The brackets stop `pkill` from matching a command line that contains the plain text
`uvicorn serve.app`, which once made our own SSH command kill itself. The external IP is
*ephemeral*: it can change each time the VM is stopped and started, so check it in the
console before a demo.

**Checks from campus (Step 27.5).**

- **Browser:** `http://<external IP>:8000/tax?product=lemonade&jurisdiction=Yonkers`
  shows the raw JSON.
- **The same answers as hopper01:** `serve/check_api.sh http://<external IP>:8000` passes
  every check, comparing the VM's API (reading Cloud SQL) with psql on hopper01.
- **Timing:** each request takes **406–493 ms**, under the 500 ms bonus, but only just. The
  `e2-micro` spends most of that opening a new encrypted connection to Cloud SQL for every
  request. The very first request after starting took 1.3 s, and while Debian was
  installing updates right after boot, requests took 1–2 s. Before a demo, start the VM
  early and send one request to warm it up.
- **Campus drops some attack URLs.** SLU's campus network drops any request whose URL looks
  like SQL injection (`' OR '1'='1`, `DROP TABLE`) before it leaves campus. Those requests
  never appear in the VM's log, and `check_api.sh` reports them as "dropped by the network",
  not as failures. Sent from inside the VM, the same inputs give the right answers: the
  default rule as a product, 404 as a place name.

## How to rebuild

```bash
./rebuild.sh
```

It needs `.env` with the owner's `DATABASE_URL`, the `.venv` with `requirements.txt`
installed, and `psql` on the `PATH`. It downloads nothing; to use a new edition of a
source, run `extract/download.py` first and update `data/raw/MANIFEST.md`. Three runs in
a row on hopper01 took 5–7 seconds each and produced identical counts, and the
regenerated CSV and JSON files were byte-for-byte identical to the committed ones.

## Issues we ran into

| Problem | What happened | Fix |
|---|---|---|
| No `psql` on a Windows laptop | Steps 18–22 need `psql` | Installed only the PostgreSQL command-line tools (`winget install PostgreSQL.PostgreSQL.18` with the installer's `--enable-components commandlinetools`); the first attempt was cancelled at the Windows admin prompt and worked the second time |
| `run_all.sh` failed on Windows | It called `.venv/bin/python`, but a Windows venv keeps Python in `.venv/Scripts/` | Both scripts now use whichever exists |
| Shell scripts and CRLF | Git on Windows can check `.sh` files out with CRLF line endings, which bash can't run | `.gitattributes` keeps `*.sh` at LF |
| A bare `ANALYZE` printed 11 warnings | It also tries the system catalogs, which we don't own | `verify.sql` analyzes only our nine tables |
| Our JSON checker "couldn't find" a resale rule | `get_text(" ")` added spaces around links (`Form ST-120 , Resale Certificate .`) | Use `get_text()` with no separator; the data was right |
| MCTD membership broke 3NF | Working through the FDs showed a city's `*` is always its county's, a transitive dependency | Moved membership into `mctd_member`, and the transform checks the PDF agrees with itself |
| `NOTICE: table … does not exist, skipping` on the first `schema.sql` run | `DROP TABLE IF EXISTS` on an empty database | Expected; harmless, and gone on later runs |
| Running `load.py` twice | `UniqueViolation` on `source_pkey` | Expected: run `schema.sql` first (or `rebuild.sh`); nothing was changed, which shows the load is all-or-nothing |
