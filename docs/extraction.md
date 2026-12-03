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
- **Merged "except" cells losing the city's name (Pub 718):** pdfplumber merges multi-line jurisdiction cells (e.g. a county plus several exception cities) into a single cell attached to the first row, leaving the follow-on rows with a blank jurisdiction but their own real rate/code. We initially left this as-is per the "raw, no interpretation" rule and just documented every instance found during spot-checking (Step 6.3). Step 10 revisited that call and fixed it: `extract/extract_pub718.py` now walks each column top to bottom and hands each extra line of a merged cell to the next blank-named row in that column, so every row gets a real name.
- **Wrong assumption about the beverages page's HTML structure:** we initially assumed the "Taxable/Nontaxable beverages include:" lead-in text was a `<p>` right before each `<ul>`. The page actually lays the lists out in an HTML `<table>`, with the lead-in in a `<strong>` tag in the previous table row. Caught by testing the script's output before considering Step 7.1 done, and fixed by looking up the enclosing `<table>` instead of a sibling `<p>`.
- **Boilerplate disclaimer misattributed to a rule section:** every NY tax bulletin ends with a standard "Note: A Tax Bulletin is an informational document…" disclaimer paragraph. It has no heading of its own, so our sibling-based section-boundary logic initially attached it to "Purchases for resale" as if it were a fourth rule. Fixed by explicitly filtering out that exact boilerplate text.

## Publication 718 — `data/extracted/pub718_rates.csv`

**Result: all checks passed.** The verification below (Steps 6.1–6.4) was run against the first version of `extract/extract_pub718.py`, which left merged-cell rows blank-named by design. Step 10 later changed that design — see "Step 10: filling in the blank names" at the end of this section for the current, correct behavior.

### Shell checks (Step 6.1)

- `file data/extracted/pub718_rates.csv` → recognized as CSV text.
- `wc -l` reports **104** lines, not the 86 you'd expect from 85 data rows + 1 header. This is *not* a defect: a few jurisdiction cells contain a real newline character (e.g. the PDF prints "St. Lawrence – except" and "Ogdensburg (city)" on two lines inside one table cell), and our CSV preserves that as a quoted multi-line field, exactly as printed. `wc -l` counts raw newlines, including the ones inside quotes, so it isn't a valid way to count CSV rows here — a CSV-aware reader (pandas) is required instead.
- `head` confirms the header row and spot-shows unicode fraction rates (`8¼`, `8½`) coming through unconverted, as required for raw (Stage 2) data.

### pandas checks (Step 6.2)

- **Row count:** 85 data rows in the CSV, matching an independent count of non-blank (jurisdiction, rate, code) groups taken directly from the PDF's extracted table (also 85).
- **Blanks:** 18 blank `jurisdiction`, 8 blank `rate`, 8 blank `reporting_code`. All are expected, not missing data:
  - Blank `jurisdiction` with a real rate/code = a city whose name was merged into a county's multi-line cell above it (e.g. Ogdensburg, Rome, Utica, Mount Vernon, New Rochelle, White Plains, Yonkers, Olean, Salamanca). The name and the rate/code are both present in the raw data, just on different CSV rows, because that's how pdfplumber parsed the merged PDF cell.
  - Blank `rate`/`reporting_code` = an NYC borough cross-reference row (e.g. "Kings (Brooklyn) – see New York City") that has no rate of its own in the source table.
- **Duplicate reporting codes:** none found among the 77 non-blank codes.
- **Rate range:** every parsed rate falls between 4% (New York State only) and 8.875% (New York City, printed as `8⅞`) — a plausible range for NY combined sales tax.

### Manual spot-check (Step 6.3)

10 randomly sampled rows were compared by hand against the PDF text. All 10 matched. Two required extra care to confirm correctness rather than error, both following the same "merged-cell" pattern as above:

- A blank-jurisdiction row with rate `8⅜` / code `6861` initially looked suspicious, but tracing it back to the PDF confirmed it's New Rochelle's own entry — its name was merged into the "*Westchester – except..." cell along with Mount Vernon, White Plains, and Yonkers, while each city's own rate/code appears on its own row.
- "Manhattan – see New York City" and "New York (Manhattan) – see New York City" looked like a possible duplicate, but are two legitimate, separate rows: NYC boroughs are cross-referenced once under their common name (Manhattan, Brooklyn, Staten Island) and once under their official county name (New York, Kings, Richmond) — confirmed all 8 expected cross-reference rows are present and distinct.

### Takeaway (as of Step 6)

The "except" / merged-cell pattern (a county or group cell spans multiple printed lines, with only the first line's row carrying the group's own rate/code, and each subsequent city's rate/code on its own row with a blank jurisdiction) shows up repeatedly: Ogdensburg, Rome/Utica, Olean/Salamanca, and the four Westchester cities. At the time, we treated this as a real structural quirk of the PDF table, not an extraction bug, and deliberately left it unresolved per the Stage 2 rule ("raw means exactly as printed, no interpretation") — see Step 10 below for why we changed our minds.

### Step 10: filling in the blank names

On review, a blank `jurisdiction` with a real rate/code wasn't actually more "raw" than resolving it — the name for each row is printed on the page, just physically on a different line of the same table cell, so reattaching it isn't an interpretation of the *rate*, it's finishing the parse of the *cell*. `extract/extract_pub718.py` was updated to:

- Walk each of the three column groups top to bottom, splitting any jurisdiction cell with embedded newlines into its individual lines.
- Hand the first line to the row the cell is attached to, and queue the rest, in order, for the next rows in that column that have no jurisdiction of their own.
- Strip each line's own leading `*` into `footnote_marker` individually (needed because, e.g., every line of the Westchester cell — Westchester, Mount Vernon, New Rochelle, White Plains, Yonkers — has its own `*`).
- Raise an error instead of writing a blank name, if a blank-named row is ever found with no queued line left to give it (guards against a future PDF edition changing the table layout in a way the script doesn't expect).
- Write rows in reading order (column 1 top to bottom, then column 2, then column 3) instead of interleaved by physical table row, so rows that used to be split across the file (like Westchester's cities) now read as a contiguous block.

**Result after the fix:** 85 rows, **0** blank jurisdictions (down from 18), `wc -l` now agrees exactly with the row count (86 = 85 rows + 1 header, since no field contains an embedded newline anymore), and the two rows called out as examples both match exactly: `Ogdensburg (city),8,4012,` and `Yonkers (city),8⅞,6511,*`. Verified by deleting `data/extracted/` and rerunning `extract/run_all.sh` from scratch.

## Beverages bulletin — `data/extracted/beverages.csv`

**Result: all checks passed**, after two fixes to `extract/extract_beverages.py` made during development (see below) — both caught before the script was considered done, not left as open issues.

### Shell checks (Step 8.1)

- `file data/extracted/beverages.csv` → recognized as CSV text.
- `wc -l` reports **26** lines, which *does* match the expected 25 data rows + 1 header exactly — unlike the Pub 718 CSV, none of this file's fields contain embedded newlines, so there's no quoting-related overcount here.
- `head` confirms the header row and the first few "Taxable" product rows read correctly, including the `<em>Yoo-hoo</em>` brand-name example merging cleanly into its sentence.

### Completeness and spot-check (Step 8.2)

- Independently re-parsed the two product `<ul>` lists straight from the HTML (21 items: 11 taxable + 10 nontaxable) and confirmed every single one has a matching row in the CSV, with none missing and no unexpected extras.
- Manually spot-checked 5 random rows against the page text — all 5 matched exactly, including taxable/nontaxable labeling.

### Issues found and fixed during extraction (Step 7.1)

- The script's first version assumed the "Taxable/Nontaxable beverages include:" lead-in text was a `<p>` immediately before each `<ul>`. In the real page, the lists sit inside a layout `<table>`, and the lead-in is a `<strong>` tag in the table's previous row. Fixed by looking up `ul.find_parent("table")` and reading its `<strong>` text instead.
- A boilerplate legal disclaimer paragraph ("Note: A Tax Bulletin is an informational document…") that every NY tax bulletin includes has no `<h2>` of its own, so it was initially getting attributed to the "Purchases for resale" section as if it were a fourth rule. Fixed by explicitly filtering out that exact boilerplate text.

### Takeaway

This source has no tabular structure at all — taxability has to be read out of prose and bullet lists, and the only reliable way to tell "is this really part of section X" is to walk actual DOM relationships (parent tables, sibling headings) rather than assume a flat paragraph structure. The two bugs above were both caught by actually running the script and inspecting its output before marking the extraction step done, rather than assuming the first working version was correct.
