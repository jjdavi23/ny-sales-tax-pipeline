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

What the finished project has to do:

- [ ] A web front end where you can look up the sales tax rate for a food or beverage product in any New York jurisdiction
  - Bonus: no front end at all — query the API/MCP directly through Claude
- [ ] It tells you when a product is tax-exempt
- [ ] The tax law data is interpreted and stored in a documented JSON format
- [ ] The data is stored in a database
- [ ] An API or MCP tool can query tax rates and exemptions
  - Bonus: a rate lookup takes under 500 ms

Grading: data accuracy (25%), schema design (20%), technical implementation (25%), documentation (15%), and a 5-minute live demo and presentation (15%).

## Repository layout

```
.
├── README.md          this file
├── .env.example       template for local settings — copy it to .env
├── docs/
│   ├── source.md      Stage 1: source evaluation
│   └── ai-log.md      every AI prompt we used, and what we did with the result
├── data/
│   ├── raw/           the original PDF and HTML, exactly as downloaded
│   └── processed/     the JSON our transform step produces
├── extract/           Stage 2 scripts
├── transform/         Stage 3 — JSON schema and transform scripts
├── store/             Stage 4 — database schema and load scripts
└── serve/             Stage 5 — API / MCP server and front end
```

## Tech stack

To be decided as a team, and recorded here once chosen:

- Language:
- Database:
- API / MCP framework:
- Front end:

## Getting started

```bash
git clone https://github.com/jjdavi23/ny-sales-tax-pipeline.git
cd ny-sales-tax-pipeline
cp .env.example .env     # then fill in your own values; .env is never committed
```

Setup steps for each stage will be added as they are built.

## Working together

- **Pull before you start working:** `git pull`
- **Commit small, with clear messages**, and push often so nobody works from a stale copy
- **Never commit `.env`, passwords, or API keys.** This repository is public. `.gitignore` excludes `.env`, but check `git status` before every commit anyway
- **Log every AI prompt in [`docs/ai-log.md`](docs/ai-log.md).** We're responsible for understanding everything the AI helped with, so each entry records what we asked, what we used, and what we checked
