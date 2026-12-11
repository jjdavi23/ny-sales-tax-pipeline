# Stage 2 — Extraction verification

Deliverable: proof that the extracted data matches the source, plus a record of how we checked it.

## Method and tools

- **Pub 718 (PDF):** [`pdfplumber`](https://github.com/jsvine/pdfplumber) opens `data/raw/pub718.pdf` and extracts its one table, then [`pandas`](https://pandas.pydata.org/) builds the parsed rows into a DataFrame and writes `data/extracted/pub718_rates.csv`. See `extract/extract_pub718.py`.
- **Beverages bulletin (HTML):** [`BeautifulSoup`](https://www.crummy.com/software/BeautifulSoup/) (`beautifulsoup4`) parses `data/raw/beverages_sold_by_food_stores.html`, and pandas writes `data/extracted/beverages.csv`. See `extract/extract_beverages.py`.
- Both scripts only read from `data/raw/` and only write to `data/extracted/` — they never modify the raw source files.
- Both scripts keep values exactly as printed (no unit conversion, no interpretation of conditions) per the Stage 2 rule; that work happens later, in Stage 3 (Transform).

## How to rerun the extraction

```
.venv/bin/pip install -r requirements.txt   # once, if you haven't already
extract/run_all.sh
```

`run_all.sh` runs both extraction scripts in order and uses `set -e`, so it stops immediately if either script fails instead of silently producing a partial `data/extracted/`.

## Problems we hit and how we handled them

- **`wc -l` overcounting CSV rows (Pub 718):** some jurisdiction cells contained a real newline (the PDF prints a city name on a second line inside one table cell), which our CSV preserved as a quoted multi-line field. `wc -l` counted those embedded newlines as extra lines, so it wasn't a valid row-counter for this file — we used `pandas.read_csv(...).shape[0]` instead while this was still the case. Full writeup below under Step 6.1. This stopped being an issue once Step 10 split each line into its own row (see below) — `wc -l` now agrees with the real row count.
- **The script lost city names out of merged "except" cells (Pub 718):** pdfplumber merges a multi-line jurisdiction cell (e.g. a county plus several exception cities) into a single cell attached to the first physical row, leaving the follow-on rows with a blank jurisdiction but their own real rate/code — so the first version of the script wrote those city names nowhere at all. We initially treated this as a structural quirk rather than a bug and just documented every instance found during spot-checking (Step 6.3). We caught the real cause by comparing the table parser's cell boxes against each word's own position on the page (`page.extract_words()`): a city name like "Ogdensburg (city)" is printed at its own line position that falls inside the *next* physical row's vertical range, even though the table parser had merged it into the taller cell above. That proved the name wasn't missing from the page, only mis-attached by the table parser — see "How we caught it" under the Pub 718 section below. Step 10 fixed it: `extract/extract_pub718.py` now walks each column top to bottom and hands each extra line of a merged cell to the next blank-named row in that column, so every row gets a real name.
- **Wrong assumption about the beverages page's HTML structure:** we initially assumed the "Taxable/Nontaxable beverages include:" lead-in text was a `<p>` right before each `<ul>`. The page actually lays the lists out in an HTML `<table>`, with the lead-in in a `<strong>` tag in the previous table row. Caught by testing the script's output before considering Step 7.1 done, and fixed by looking up the enclosing `<table>` instead of a sibling `<p>`.
- **Boilerplate disclaimer misattributed to a rule section:** every NY tax bulletin ends with a standard "Note: A Tax Bulletin is an informational document…" disclaimer paragraph. It has no heading of its own, so our sibling-based section-boundary logic initially attached it to "Purchases for resale" as if it were a fourth rule. Fixed by explicitly filtering out that exact boilerplate text.

## Publication 718 — `data/extracted/pub718_rates.csv`

**Result: all checks passed**, against the current version of `extract/extract_pub718.py` (post–Step 10). The first version of the script shipped with a real bug — it lost city names out of merged "except" cells — which the checks below caught and Step 10 fixed. That history is kept inline below instead of split into a separate "what changed later" section, since it's how we actually got to the passing result.

### Shell checks (Step 6.1)

- `file data/extracted/pub718_rates.csv` → recognized as CSV text.
- `wc -l` reports **86** lines, matching the expected 85 data rows + 1 header exactly. (Before Step 10, this reported 104: a few jurisdiction cells contained a real embedded newline — e.g. "St. Lawrence – except" and "Ogdensburg (city)" printed on two lines inside one table cell — which our CSV preserved as a quoted multi-line field, and `wc -l` counts newlines inside quotes too. Step 10 split each line into its own row, so no field has an embedded newline anymore and `wc -l` is a valid row-counter again.)
- `head` confirms the header row and spot-shows unicode fraction rates (`8¼`, `8½`) coming through unconverted, as required for raw (Stage 2) data.

### pandas checks (Step 6.2)

- **Row count:** 85 data rows in the CSV, matching an independent count of non-blank (jurisdiction, rate, code) groups taken directly from the PDF's extracted table (also 85).
- **Blanks:** **0** blank `jurisdiction` (down from 18 in the first version — see "How we caught the lost city names" below), 8 blank `rate`, 8 blank `reporting_code`. The remaining blanks are expected, not missing data: each is an NYC borough cross-reference row (e.g. "Kings (Brooklyn) – see New York City") that has no rate of its own in the source table.
- **Duplicate reporting codes:** none found among the 77 non-blank codes.
- **Rate range:** every parsed rate falls between 4% (New York State only) and 8.875% (New York City, printed as `8⅞`) — a plausible range for NY combined sales tax.

### How we caught the lost city names

The first version of the script left a merged-cell row's jurisdiction blank whenever pdfplumber's table parser attached a multi-line cell to the row above. 18 rows came out that way — each with a real rate and reporting code, but no name — which we initially logged as a structural quirk of the PDF rather than investigating further.

To check whether those names were really absent from the page or just mis-parsed, we compared the table parser's own row/cell boxes (`table.rows[i].bbox` / `.cells`, from pdfplumber's internal table-row numbering, not the final CSV's rows) against each word's independent position on the page (`page.extract_words()`, which reports each line's `top`/`x0` regardless of how the table parser grouped cells). For the St. Lawrence/Ogdensburg pair:

- Table-parser row 1 has a jurisdiction cell spanning `top=348.25` to `bottom=373.75` — two physical text-lines tall — containing `"St. Lawrence – except\nOgdensburg (city)"`, with rate `8` / code `4091`.
- Table-parser row 2's jurisdiction cell is `None` (merged away), but its own rate/code cell (`8` / `4012`) occupies `top=360.75` to `bottom=373.75`.
- The word `"Ogdensburg"` is independently printed at `top=364.9` — inside row 2's vertical range, not row 1's.

So "Ogdensburg (city)" is physically the second line of row 1's cell, but it sits at the same height on the page as row 2's rate and code. The table parser had merged two visual rows into one cell; the name wasn't missing from the page, it was attached to the wrong row. The same pattern held for every other blank-jurisdiction row we checked (e.g. the five-line Westchester cell at table-parser rows 21–22, where `*Mount Vernon (city)` lines up with its own rate/code row the same way).

### Step 10: the fix

Once we knew the name for each row *is* printed on the page, just on a different physical line of the same table cell, filling it in stopped being an interpretation of the rate (which would belong in Stage 3) and became finishing the parse of the cell. `extract/extract_pub718.py` was updated to:

- Walk each of the three column groups top to bottom, splitting any jurisdiction cell with embedded newlines into its individual lines.
- Hand the first line to the row the cell is attached to, and queue the rest, in order, for the next rows in that column that have no jurisdiction of their own.
- Strip each line's own leading `*` into `footnote_marker` individually (needed because, e.g., every line of the Westchester cell — Westchester, Mount Vernon, New Rochelle, White Plains, Yonkers — has its own `*`).
- Raise an error instead of writing a blank name, if a blank-named row is ever found with no queued line left to give it, if a resolved name comes out as an empty string, or if a merged cell still has lines left over with no row to give them to (guards against a future PDF edition changing the table layout in a way the script doesn't expect — Step 10.5).
- Write rows in reading order (column 1 top to bottom, then column 2, then column 3) instead of interleaved by physical table row, so rows that used to be split across the file (like Westchester's cities) now read as a contiguous block.

**Result after the fix:** 85 rows, **0** blank jurisdictions (down from 18), `wc -l` agrees exactly with the row count (86 = 85 rows + 1 header, since no field contains an embedded newline anymore), and the two rows called out as examples both match exactly: `Ogdensburg (city),8,4012,` and `Yonkers (city),8⅞,6511,*`. Verified by deleting `data/extracted/` and rerunning `extract/run_all.sh` from scratch.

### Manual spot-check (Step 6.3)

10 randomly sampled rows were compared by hand against the PDF text, against the fixed script's output. All 10 matched, including:

- New Rochelle's own row (rate `8⅜` / code `6861`), now carrying its real name instead of a blank jurisdiction.
- "Manhattan – see New York City" and "New York (Manhattan) – see New York City", which looked like a possible duplicate but are two legitimate, separate rows: NYC boroughs are cross-referenced once under their common name (Manhattan, Brooklyn, Staten Island) and once under their official county name (New York, Kings, Richmond) — confirmed all 8 expected cross-reference rows are present and distinct.

### Takeaway

The "except" / merged-cell pattern (a county or group cell spans multiple printed lines, with only the first line's row carrying the group's own rate/code, and each subsequent city's rate/code on its own row) shows up repeatedly: Ogdensburg, Rome/Utica, Olean/Salamanca, and the four Westchester cities. We first mistook it for a harmless structural quirk and nearly shipped it as 18 nameless rows; comparing the table parser's cells against independent word positions is what turned "the PDF just looks like this" into "the parser dropped data we can recover," and is the check we'd reach for first if a future row ever comes out blank-named again.

## Beverages bulletin — `data/extracted/beverages.csv`

**Result: all checks passed**, after two fixes to `extract/extract_beverages.py` made during development (see below) — both caught before the script was considered done, not left as open issues.

### Shell checks (Step 8.1)

- `file data/extracted/beverages.csv` → recognized as CSV text.
- `wc -l` reports **28** lines, which *does* match the expected 27 data rows + 1 header exactly (25 when this check was first run; Step 11.2 added the bulletin's two Introduction paragraphs as rule rows) — unlike the Pub 718 CSV, none of this file's fields contain embedded newlines, so there's no quoting-related overcount here.
- `head` confirms the header row and the first few "Taxable" product rows read correctly, including the `<em>Yoo-hoo</em>` brand-name example merging cleanly into its sentence.

### Completeness and spot-check (Step 8.2)

- Independently re-parsed the two product `<ul>` lists straight from the HTML (21 items: 11 taxable + 10 nontaxable) and confirmed every single one has a matching row in the CSV, with none missing and no unexpected extras.
- Manually spot-checked 5 random rows against the page text — all 5 matched exactly, including taxable/nontaxable labeling.

### Issues found and fixed during extraction (Step 7.1)

- The script's first version assumed the "Taxable/Nontaxable beverages include:" lead-in text was a `<p>` immediately before each `<ul>`. In the real page, the lists sit inside a layout `<table>`, and the lead-in is a `<strong>` tag in the table's previous row. Fixed by looking up `ul.find_parent("table")` and reading its `<strong>` text instead.
- A boilerplate legal disclaimer paragraph ("Note: A Tax Bulletin is an informational document…") that every NY tax bulletin includes has no `<h2>` of its own, so it was initially getting attributed to the "Purchases for resale" section as if it were a fourth rule. Fixed by explicitly filtering out that exact boilerplate text.

### Takeaway

This source has no tabular structure at all — taxability has to be read out of prose and bullet lists, and the only reliable way to tell "is this really part of section X" is to walk actual DOM relationships (parent tables, sibling headings) rather than assume a flat paragraph structure. The two bugs above were both caught by actually running the script and inspecting its output before marking the extraction step done, rather than assuming the first working version was correct.
