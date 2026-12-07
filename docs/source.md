# Stage 1 — Source evaluation

Deliverable: for each source, its URL, format, and update cadence, plus an assessment of how reliable and well-structured it is.

## Publication 718 — Sales and Use Tax Rates by Jurisdiction

- **URL:** https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf
- **Publisher:** New York State Department of Taxation and Finance
- **Format:** PDF

<!--
  This comment explains where the "Edition / effective date" value below came
  from, so a teammate doesn't have to re-open the PDF to verify it: the
  edition code and effective date are both printed on the page itself,
  directly under the "Publication 718" title. We found them in Step 3.1 by
  running pdfplumber's extract_text() on page 1 and reading the first few
  lines of the output.
-->
- **Edition / effective date we used:** Publication 718 (2/25), effective March 1, 2025. The exact copy we extracted from is pinned in `data/raw/MANIFEST.md` by SHA-256 checksum, so we can always prove which edition our data came from.

<!--
  "Update cadence" isn't stated on the PDF itself — we inferred it from how
  NYS structures this publication series. Pub 718 only gets a new edition
  when a jurisdiction's rate actually changes (there's no fixed monthly or
  yearly schedule). We know this because: (1) the edition code "(2/25)" is a
  month/year stamp, not a sequence number, meaning editions are dated to when
  they were issued, not a routine release; and (2) the document explicitly
  points to a companion publication, Pub 718-A ("Enactment and Effective
  Dates of Sales and Use Tax Rates"), for historical rate changes — which
  only makes sense if 718 itself is replaced irregularly, whenever a rate
  changes, not on a fixed clock.
-->
- **Update cadence:** Irregular / event-driven — a new edition is issued whenever any jurisdiction's combined rate changes, not on a fixed schedule. (Confirmed indirectly: the doc references Pub 718-A for historical rate changes, which implies 718 itself only reflects the *current* rate set.)

<!--
  "Reliability" is about how much we should trust this as ground truth, not
  how well-formatted it is (that's "Structure" below). We rate it high
  because it's a primary source (the taxing authority itself, not a
  secondhand summary), and it even self-corrects: items that changed from the
  prior edition are visually flagged in the PDF.
-->
- **Reliability:** High. This is the primary source — published directly by the NYS Department of Taxation and Finance, not a third-party summary — and it's the document businesses use when filing sales tax returns. The PDF also marks any rate that changed since the last edition in **bold italics** (e.g. `*Suffolk 8¾ 4711` is bold-italic in our copy), which is a built-in diff against the previous version and makes it easier to catch what moved.

<!--
  "Structure" documents the layout quirks we found by hand (ls -la, file)
  and programmatically (pdfplumber) in Step 3.1, so whoever writes
  extract/extract_pub718.py in Step 5 knows what to expect and doesn't have
  to rediscover these quirks from scratch.
-->
- **Structure — how the data is laid out, and what makes it hard to extract:**
  - It's a **single page** (612 × 792 pt, i.e. standard US Letter) containing **one table** with 30 rows, but the table isn't one simple list — it's **three repeated column-groups** (`County or other locality`, `Tax rate %`, `Reporting code`) placed side by side so the page reads in three vertical bands rather than top-to-bottom. A naive "read row by row" extraction would need to split each physical row into three separate jurisdiction records.
  - Some counties have an **"— except [city]" pattern**, where the county's row states a rate "except" for a named city, and the *next* row gives that city its own reporting code (e.g. `St. Lawrence – except / Ogdensburg (city)`). The city's rate usually matches the county's "except" rate exactly — it's the reporting code, not the rate, that differs — with one exception: Yonkers is carved out of Westchester's `8⅜` "except" rate at its own, higher `8⅞`. This is still the clearest example of a **tiered/conditional rate** in this source, and the schema in Stage 3 needs to represent "a jurisdiction's rate, with a named exception inside it," not just a flat list of (place, rate) pairs.
  - A leading **asterisk (`*`)** on a jurisdiction name (e.g. `*Suffolk`, `*New York City`) is a footnote marker meaning the rate includes an extra 3/8% surcharge for the Metropolitan Commuter Transportation District (MCTD) — the footnote explaining this is printed at the bottom of the table, not next to each row, so it has to be captured separately and joined back to the flagged rows.
  - Several rows are **blank placeholders** (e.g. "`*Kings (Brooklyn) – see New York City`" has no rate or code of its own — it just points to the New York City entry) because the five NYC boroughs share one combined city-wide rate rather than five separate ones. These need to be handled as cross-references, not missing data.
  - Rates are printed with **Unicode fraction characters** (`¼`, `½`, `⅛`, `⅜`, `⅝`, `⅞`) instead of decimals (e.g. `8⅜` means 8.375%), which later stages will need to convert carefully — but per the Week 1 rule, Stage 2 extraction keeps them **exactly as printed**, with no conversion.

## Tax Bulletin — Beverages Sold by Food Stores

- **URL:** https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm
- **Publisher:** New York State Department of Taxation and Finance
- **Format:** HTML
- **Date accessed / last updated:** Tax Bulletin ST-65 (TB-ST-65), originally issued April 8, 2019, with a footer stamp of "Updated: October 16, 2026." We downloaded our copy on 2026-12-03 (recorded in `data/raw/MANIFEST.md` with its SHA-256 checksum).
- **Update cadence:** Irregular — bulletins are revised whenever NYS tax guidance changes, not on a fixed schedule. The gap between the 2019 issue date and the 2026 "Updated" stamp shows this bulletin can go years without a revision, then get a content update without a new bulletin number.
- **Reliability:** High. It's a primary source published directly by the NYS Department of Taxation and Finance, and it cites the specific Tax Law sections, regulations, and TSB memoranda it's based on. The page does include a disclaimer that bulletins are "accurate as of the date issued" and may not reflect later law changes, so for anything time-sensitive we should cross-check against the cited Tax Law sections rather than trusting the bulletin alone.
- **Structure — how the rules are laid out, and what makes them hard to turn into data:**
  - The page is organized as plain `<h2>` sections (Introduction, Bottle deposits, Exempt purchasers, Coupons and food stamps, Purchases for resale, References) rather than a table, so there's no row/column structure to extract — the rules have to be read out of paragraphs and bullet lists.
  - The core taxable/exempt data lives inside the Introduction section as two **flat bullet lists**, each introduced by a plain-text lead-in paragraph rather than a heading: "Taxable beverages include:" followed by an 11-item `<ul>`, and "Nontaxable beverages include:" followed by a 10-item `<ul>`. Each list item names a product category with examples in parentheses (e.g. "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail)") — the taxability condition is embedded in the sentence, not in a separate field.
  - Several items are **conditional rather than flatly taxable/exempt**: "fruit drinks... that contain less than 70% natural fruit juice" are taxable while "70%-100% non-carbonated natural fruit juice" is not, so the juice-percentage threshold has to be captured as a rule, not just a yes/no flag on "fruit juice."
  - A handful of items are phrased as **exceptions to an otherwise-exempt category**: "nonalcoholic beer, spirits, and wine (containing less than 0.5% alcohol, but not alcohol free)" are taxable, while "alcohol-free wine (zero percent alcohol)" is exempt — the dividing line is a specific alcohol-content threshold embedded in prose.
  - Beyond the two lists, **separate sections describe buyer- or transaction-based exemptions** that aren't properties of the product at all: bottle deposits are never taxed; sales to an exempt organization holding Form ST-119.1 aren't taxed; and purchases for resale under Form ST-120 aren't taxed at that step (the buyer collects tax later when reselling). One case is explicitly asymmetric: a restaurant can buy an otherwise-exempt beverage tax-free, but still owes tax when it resells that same beverage as part of a taxable restaurant meal — so "taxable or exempt" can depend on who's buying and why, not just what's being bought.
  - The HTML mixes in a **non-data aside**: a note that any italicized brand name (e.g. *Yoo-hoo*) is just an illustrative example, not an endorsement — this text needs to be filtered out rather than parsed as a product rule.
