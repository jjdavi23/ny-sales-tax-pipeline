# Extraction

| Source | Script | Tools | Output |
|---|---|---|---|
| Publication 718 | `extract/extract_pub718.py` | pdfplumber, pandas | `data/extracted/pub718_rates.csv`, 85 rows |
| Tax Bulletin ST-65 | `extract/extract_beverages.py` | Beautiful Soup, pandas | `data/extracted/beverages.csv`, 27 rows |

The scripts copy everything exactly as printed and never change the files in `data/raw/`.

## Run it again

```bash
extract/run_all.sh
```

This uses the files we already saved. To get new copies from the state, run
`extract/download.py` first, then update the checksums in `data/raw/MANIFEST.md`.

## Problems we hit

**We lost 18 city names.** The PDF puts a county and its cities in one table cell, so pdfplumber
gave the whole cell to the county's row and left the city rows with no name. At first we thought
that was just how the PDF looked. Then we compared where each word sits on the page:
"Ogdensburg" is printed at the same height as the row with the missing name, so the name was
there and our script was dropping it. Now the script splits those cells line by line and gives
each name to its row. It stops with an error if any row has no name.

**The beverage lists weren't where we expected.** We looked for a paragraph above each list, but
the page puts the lists inside a table with the label in bold.

**A disclaimer looked like a tax rule.** Every bulletin ends with the same note, and it was
being added to the "Purchases for resale" section. We skip it now.

## How we checked it

**Publication 718**

- 85 rows, the same number as the PDF, with no blank names and no repeated codes
- 8 rows have no rate, and all 8 are "see New York City" rows
- Rates run from 4% to 8.875%
- We compared 10 random rows with the PDF by hand, and all 10 matched

**Tax Bulletin ST-65**

- All 21 listed items are there, 11 taxable and 10 exempt
- We compared 5 random rows with the page by hand, and all 5 matched
