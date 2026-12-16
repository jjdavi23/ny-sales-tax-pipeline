# Project requirements

The spec for the *Government Tax Data Curation Pipeline* project, and our plan for it.

## Goal

Turn New York State's sales tax publications into something you can search. A user looks up the
sales tax on a beverage in any New York jurisdiction and sees whether it's exempt.

Teams of 3, about 3 weeks, with our choice of tools.

## Acceptance criteria

- [x] A front-end web application where you can look up the sales tax rate for a food or beverage product in any New York jurisdiction (the professor said raw JSON in a browser is enough)
  - [ ] **Bonus:** no front end at all, Claude runs the query against our API/MCP (skipped, the professor told us to leave MCP out)
- [x] It tells you when a product is tax-exempt
- [x] We interpret the tax law and choose an appropriate JSON format to store it in
- [x] The data is stored in a database of our choice
- [x] An API or MCP tool lets you query the tax rate and exemption data
  - [x] **Bonus:** retrieving a product's tax rate takes under 500 milliseconds

What our own lookup has to do is in [docs/use-model.md](docs/use-model.md).

## Stages and deliverables

| Stage | What we do | Deliverable |
|---|---|---|
| 1. Source | Find a government site that publishes tax rates or rules | The source's URL, format and update cadence |
| 2. Extract | Pull the raw data out of the PDF or HTML | Raw dataset (CSV or text) |
| 3. Transform | Design a JSON schema and map the data into it | Schema definition and populated JSON file |
| 4. Store | Load the JSON into a database | Working database with sample queries |
| 5. Serve | Expose the data through an API or MCP tool | Working endpoint and a simple way to view it |

## Minimum technical requirements

| Area | Requirement |
|---|---|
| Extraction | Any method, as long as the source is documented and there's at least one PDF or HTML page |
| Data format | Valid JSON with a documented schema |
| Storage | Any database |
| Serving | Anything that returns the data programmatically |
| Rendering | A simple, working way to view the data |

## Grading rubric

| Criterion | What's evaluated | Weight |
|---|---|---|
| Data accuracy | The extracted data matches the source (it will be spot-checked) | 25% |
| Schema design | The JSON is logical and consistent, and handles edge cases such as **tiered rates** | 20% |
| Technical implementation | The database loads correctly, and the API returns valid data | 25% |
| Documentation | Someone new can follow the source, schema, and setup | 15% |
| Presentation | We can explain the whole pipeline and demo it live in 5 minutes | 15% |

## Our plan

### Week 1: Source and Extract

- [x] **Step 1: Set up Python**
  1.1 [x] - Make a `.venv` and install pdfplumber and Beautiful Soup
  1.2 [x] - List them in `requirements.txt`
  1.3 [x] - Check: both import

- [x] **Step 2: Download the sources**
  2.1 [x] - Write `extract/download.py`
  2.2 [x] - Commit both files so anyone can check our data against them
  2.3 [x] - Record the download date and checksums in `data/raw/MANIFEST.md`
  2.4 [x] - Check: the PDF opens and shows its edition date

- [x] **Step 3: Evaluate Publication 718**
  3.1 [x] - Look at its layout, footnotes and any tiered rates
  3.2 [x] - Write it up in `docs/source.md`
  3.3 [x] - Check: read it and agree with it

- [x] **Step 4: Evaluate the beverages bulletin**
  4.1 [x] - Look at how it lists products, conditions and exceptions
  4.2 [x] - Write it up in `docs/source.md`
  4.3 [x] - Check: read it and agree with it

- [x] **Step 5: Extract Publication 718**
  5.1 [x] - Write `extract/extract_pub718.py`
  5.2 [x] - Choose the columns: name, rate as printed, reporting code, footnote marker
  5.3 [x] - Only read from `data/raw/`, never write to it
  5.4 [x] - Check: it runs with no errors

- [x] **Step 6: Verify the Publication 718 data**
  6.1 [x] - Look at the CSV with `wc -l`, `head` and `file`
  6.2 [x] - Check the row count, blanks, duplicate codes and rate range with pandas
  6.3 [x] - Compare 10 random rows with the PDF by hand
  6.4 [x] - Write the results in `docs/extraction.md`

- [x] **Step 7: Extract the beverages bulletin**
  7.1 [x] - Write `extract/extract_beverages.py`
  7.2 [x] - Choose the columns: section, product, taxable or exempt, conditions, original sentence
  7.3 [x] - Check: it runs with no errors

- [x] **Step 8: Verify the beverages data**
  8.1 [x] - Look at the CSV with `wc -l`, `head` and `file`
  8.2 [x] - Check that every product on the page is in the CSV
  8.3 [x] - Write the results in `docs/extraction.md`

- [x] **Step 9: Make it repeatable**
  9.1 [x] - Write `extract/run_all.sh`
  9.2 [x] - Document the method and the problems we hit
  9.3 [x] - Explain how to rerun the extraction
  9.4 [x] - Check: delete the CSVs, rerun, and get the same files

- [x] **Step 10: Fix the missing city names**
  10.1 [x] - Give each line of a merged cell its own row
  10.2 [x] - Write the rows in reading order
  10.3 [x] - Stop with an error if a row has no name
  10.4 [x] - Check: 85 rows and no blank names
  10.5 [x] - Also stop if a name is empty or there are city names left over

- [x] **Step 11: Clean up the beverages text**
  11.1 [x] - Fix the extra spaces around links and symbols
  11.2 [x] - Add the Introduction's paragraphs (the default rule and the definition)
  11.3 [x] - Check: those rows match the page

- [x] **Step 12: Correct the docs**
  12.1 [x] - Explain the missing city names in `docs/extraction.md`

### Week 2: Transform and Store

- [x] **Step 13: Set up the class tools**
  13.1 [x] - Add psycopg 3 and python-dotenv
  13.2 [x] - Put `DATABASE_URL` in `.env.example`, and each make our own `.env`
  13.3 [x] - Copy the class `connect.py` into `store/`
  13.4 [x] - Check: psycopg and `psql` work, and git ignores `.env`

- [x] **Step 14: Create the database**
  14.1 [x] - The owner creates it on hopper01
  14.2 [x] - Give teammates and the professor access
  14.3 [x] - Check: each of us can connect

- [x] **Step 15: Design the JSON and the tables**
  15.1 [x] - Write the use model in `docs/use-model.md`
  15.2 [x] - Document the JSON in `docs/schema.md`
  15.3 [x] - Record how we handle the tricky parts
  15.4 [x] - Design the tables and their keys
  15.5 [x] - Choose the types
  15.6 [x] - Draw the ER diagram
  15.7 [x] - Write the BCNF and 4NF analysis in `docs/normalization.md`
  15.8 [x] - Check: read the design together and agree on it

- [x] **Step 16: Transform the data**
  16.1 [x] - Write `transform/transform.py`
  16.2 [x] - Interpret each beverage sentence by hand
  16.3 [x] - Add other spellings, like "Saint Lawrence"
  16.4 [x] - Stop with an error on anything unexpected
  16.5 [x] - Print a summary of what it did
  16.6 [x] - Check: the output is valid JSON

- [x] **Step 17: Verify the JSON**
  17.1 [x] - Compare it with the original documents using a script
  17.2 [x] - Compare 10 places and 10 beverage rules by hand (team)
  17.3 [x] - Add the results to `docs/schema.md`

- [x] **Step 18: Create the tables**
  18.1 [x] - Write `store/schema.sql`
  18.2 [x] - Add indexes on the names we search by
  18.3 [x] - The owner runs it
  18.4 [x] - Check: the tables, keys and access are right

- [x] **Step 19: Load the JSON**
  19.1 [x] - Write `store/load.py` using `%s` parameters
  19.2 [x] - Insert parents before children
  19.3 [x] - Compare the row counts with the JSON, then commit
  19.4 [x] - Check: the counts match

- [x] **Step 20: Verify the database**
  20.1 [x] - Write `store/verify.sql`
  20.2 [x] - Check that `8⅞` displays correctly
  20.3 [x] - Check that only the right columns are empty
  20.4 [x] - Check: the tables match the design

- [x] **Step 21: Sample queries**
  21.1 [x] - Write `store/queries.sql`
  21.2 [x] - Write `store/lookup.py`
  21.3 [x] - Time each lookup
  21.4 [x] - Check: every answer matches the PDF or the bulletin

- [x] **Step 22: Make it repeatable**
  22.1 [x] - Write `rebuild.sh`
  22.2 [x] - Make the scripts work on Windows too
  22.3 [x] - Check: rebuild from nothing and get the same counts

- [x] **Step 23: Document the database**
  23.1 [x] - Write `docs/database.md`
  23.2 [x] - List the problems we hit
  23.3 [x] - Add the database to the README

### Week 3: Serve and Present

- [x] **Step 24: Build the API**
  24.1 [x] - Add FastAPI and uvicorn
  24.2 [x] - Write `serve/app.py` with `/tax`, `/jurisdictions` and `/beverages`
  24.3 [x] - Return JSON, with errors for a place we can't find or a failure
  24.4 [x] - Open each URL in a browser
  24.5 [x] - Check: try every endpoint with `curl`

- [x] **Step 25: Verify the API**
  25.1 [x] - Write `serve/check_api.sh` to compare the API with the database
  25.2 [x] - Time each request
  25.3 [x] - Try SQL injection on every input
  25.4 [x] - Check: every answer matches the sources

- [x] **Step 26: Move the database to Cloud SQL**
  26.1 [x] - Start the Cloud SQL instance, and stop it after each session
  26.2 [x] - Allow SLU's network and turn on the private IP
  26.3 [x] - Make a read-only user for the API
  26.4 [x] - Copy the data from hopper01
  26.5 [x] - Check: the counts match

- [x] **Step 27: Run the API on the VM**
  27.1 [x] - Start the VM and log in with SSH
  27.2 [x] - Clone the repo and install the packages
  27.3 [x] - Make the VM's own `.env`
  27.4 [x] - Start uvicorn and open port 8000
  27.5 [x] - Check: look something up from a campus browser

- [ ] **Step 28: Security**
  28.1 [ ] - Share the Cloud SQL password with teammates using RSA keys
  28.2 [x] - Write `docs/security.md`
  28.3 [x] - Check: there are no passwords or keys anywhere in the repo

- [ ] **Step 29: Final documentation**
  29.1 [x] - Write `docs/api.md`
  29.2 [x] - Finish the README
  29.3 [x] - Finish `prompts.md`
  29.4 [ ] - Check: a teammate follows the README on a fresh clone, and we fix wherever they get stuck

- [ ] **Step 30: Presentation (5 minutes, live demo)**
  30.1 [ ] - Follow one example, lemonade in Yonkers, through all five stages
  30.2 [ ] - Explain our hardest data problem and why we normalized, without jargon
  30.3 [ ] - Decide who presents each part and who runs the demo
  30.4 [ ] - Take screenshots as a backup, and start the VM and Cloud SQL early
  30.5 [ ] - Check: rehearse twice with a timer, then stop the VM and Cloud SQL
