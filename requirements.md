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
  - [x] 1.1 Make a `.venv` and install pdfplumber and Beautiful Soup
  - [x] 1.2 List them in `requirements.txt`
  - [x] 1.3 Check: both import

- [x] **Step 2: Download the sources**
  - [x] 2.1 Write `extract/download.py`
  - [x] 2.2 Commit both files so anyone can check our data against them
  - [x] 2.3 Record the download date and checksums in `data/raw/MANIFEST.md`
  - [x] 2.4 Check: the PDF opens and shows its edition date

- [x] **Step 3: Evaluate Publication 718**
  - [x] 3.1 Look at its layout, footnotes and any tiered rates
  - [x] 3.2 Write it up in `docs/source.md`
  - [x] 3.3 Check: read it and agree with it

- [x] **Step 4: Evaluate the beverages bulletin**
  - [x] 4.1 Look at how it lists products, conditions and exceptions
  - [x] 4.2 Write it up in `docs/source.md`
  - [x] 4.3 Check: read it and agree with it

- [x] **Step 5: Extract Publication 718**
  - [x] 5.1 Write `extract/extract_pub718.py`
  - [x] 5.2 Choose the columns: name, rate as printed, reporting code, footnote marker
  - [x] 5.3 Only read from `data/raw/`, never write to it
  - [x] 5.4 Check: it runs with no errors

- [x] **Step 6: Verify the Publication 718 data**
  - [x] 6.1 Look at the CSV with `wc -l`, `head` and `file`
  - [x] 6.2 Check the row count, blanks, duplicate codes and rate range with pandas
  - [x] 6.3 Compare 10 random rows with the PDF by hand
  - [x] 6.4 Write the results in `docs/extraction.md`

- [x] **Step 7: Extract the beverages bulletin**
  - [x] 7.1 Write `extract/extract_beverages.py`
  - [x] 7.2 Choose the columns: section, product, taxable or exempt, conditions, original sentence
  - [x] 7.3 Check: it runs with no errors

- [x] **Step 8: Verify the beverages data**
  - [x] 8.1 Look at the CSV with `wc -l`, `head` and `file`
  - [x] 8.2 Check that every product on the page is in the CSV
  - [x] 8.3 Write the results in `docs/extraction.md`

- [x] **Step 9: Make it repeatable**
  - [x] 9.1 Write `extract/run_all.sh`
  - [x] 9.2 Document the method and the problems we hit
  - [x] 9.3 Explain how to rerun the extraction
  - [x] 9.4 Check: delete the CSVs, rerun, and get the same files

- [x] **Step 10: Fix the missing city names**
  - [x] 10.1 Give each line of a merged cell its own row
  - [x] 10.2 Write the rows in reading order
  - [x] 10.3 Stop with an error if a row has no name
  - [x] 10.4 Check: 85 rows and no blank names
  - [x] 10.5 Also stop if a name is empty or there are city names left over

- [x] **Step 11: Clean up the beverages text**
  - [x] 11.1 Fix the extra spaces around links and symbols
  - [x] 11.2 Add the Introduction's paragraphs (the default rule and the definition)
  - [x] 11.3 Check: those rows match the page

- [x] **Step 12: Correct the docs**
  - [x] 12.1 Explain the missing city names in `docs/extraction.md`

### Week 2: Transform and Store

- [x] **Step 13: Set up the class tools**
  - [x] 13.1 Add psycopg 3 and python-dotenv
  - [x] 13.2 Put `DATABASE_URL` in `.env.example`, and each make our own `.env`
  - [x] 13.3 Copy the class `connect.py` into `store/`
  - [x] 13.4 Check: psycopg and `psql` work, and git ignores `.env`

- [x] **Step 14: Create the database**
  - [x] 14.1 The owner creates it on hopper01
  - [x] 14.2 Give teammates and the professor access
  - [x] 14.3 Check: each of us can connect

- [x] **Step 15: Design the JSON and the tables**
  - [x] 15.1 Write the use model in `docs/use-model.md`
  - [x] 15.2 Document the JSON in `docs/schema.md`
  - [x] 15.3 Record how we handle the tricky parts
  - [x] 15.4 Design the tables and their keys
  - [x] 15.5 Choose the types
  - [x] 15.6 Draw the ER diagram
  - [x] 15.7 Write the BCNF and 4NF analysis in `docs/normalization.md`
  - [x] 15.8 Check: read the design together and agree on it

- [x] **Step 16: Transform the data**
  - [x] 16.1 Write `transform/transform.py`
  - [x] 16.2 Interpret each beverage sentence by hand
  - [x] 16.3 Add other spellings, like "Saint Lawrence"
  - [x] 16.4 Stop with an error on anything unexpected
  - [x] 16.5 Print a summary of what it did
  - [x] 16.6 Check: the output is valid JSON

- [x] **Step 17: Create the tables**
  - [x] 17.1 Write `store/schema.sql`
  - [x] 17.2 Add indexes on the names we search by
  - [x] 17.3 The owner runs it
  - [x] 17.4 Check: the tables, keys and access are right

- [x] **Step 18: Load the JSON**
  - [x] 18.1 Write `store/load.py` using `%s` parameters
  - [x] 18.2 Insert parents before children
  - [x] 18.3 Compare the row counts with the JSON, then commit
  - [x] 18.4 Check: the counts match

- [x] **Step 19: Verify the database**
  - [x] 19.1 Write `store/verify.sql`
  - [x] 19.2 Check that `8⅞` displays correctly
  - [x] 19.3 Check that only the right columns are empty
  - [x] 19.4 Check: the tables match the design

- [x] **Step 20: Sample queries**
  - [x] 20.1 Write `store/queries.sql`
  - [x] 20.2 Write `store/lookup.py`
  - [x] 20.3 Time each lookup
  - [x] 20.4 Check: every answer matches the PDF or the bulletin

- [x] **Step 21: Make it repeatable**
  - [x] 21.1 Write `rebuild.sh`
  - [x] 21.2 Make the scripts work on Windows too
  - [x] 21.3 Check: rebuild from nothing and get the same counts

- [x] **Step 22: Document the database**
  - [x] 22.1 Write `docs/database.md`
  - [x] 22.2 List the problems we hit
  - [x] 22.3 Add the database to the README

### Week 3: Serve and Present

- [x] **Step 23: Build the API**
  - [x] 23.1 Add FastAPI and uvicorn
  - [x] 23.2 Write `serve/app.py` with `/tax`, `/jurisdictions` and `/beverages`
  - [x] 23.3 Return JSON, with errors for a place we can't find or a failure
  - [x] 23.4 Open each URL in a browser
  - [x] 23.5 Check: try every endpoint with `curl`

- [x] **Step 24: Verify the API**
  - [x] 24.1 Write `serve/check_api.sh` to compare the API with the database
  - [x] 24.2 Time each request
  - [x] 24.3 Try SQL injection on every input
  - [x] 24.4 Check: every answer matches the sources

- [x] **Step 25: Move the database to Cloud SQL**
  - [x] 25.1 Start the Cloud SQL instance, and stop it after each session
  - [x] 25.2 Allow SLU's network and turn on the private IP
  - [x] 25.3 Make a read-only user for the API
  - [x] 25.4 Copy the data from hopper01
  - [x] 25.5 Check: the counts match

- [x] **Step 26: Run the API on the VM**
  - [x] 26.1 Start the VM and log in with SSH
  - [x] 26.2 Clone the repo and install the packages
  - [x] 26.3 Make the VM's own `.env`
  - [x] 26.4 Start uvicorn and open port 8000
  - [x] 26.5 Check: look something up from a campus browser

- [ ] **Step 27: Security**
  - [ ] 27.1 Share the Cloud SQL password with teammates using RSA keys
  - [x] 27.2 Write `docs/security.md`
  - [x] 27.3 Check: there are no passwords or keys anywhere in the repo

- [x] **Step 28: Final documentation**
  - [x] 28.1 Write `docs/api.md`
  - [x] 28.2 Finish the README
  - [x] 28.3 Finish `prompts.md`
