# Sources

Both documents come straight from the New York State Department of Taxation and Finance. We
downloaded them on December 3, 2026. The checksums are in
[MANIFEST.md](../data/raw/MANIFEST.md).

## Publication 718: the tax rates

- **URL:** https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf
- **Format:** PDF, one page with one table
- **Edition:** Publication 718 (2/25), effective March 1, 2025
- **Updated:** whenever a rate changes, not on a set schedule
- **Reliability:** high. It's the state's own list of current rates.

What made it hard to extract:

- The table is three lists side by side, so one row holds up to three places.
- A county and its cities can share one cell, like "St. Lawrence – except" with "Ogdensburg
  (city)" under it. Each city still has its own rate and code.
- A `*` before a name means the rate includes ⅜% for the Metropolitan Commuter Transportation
  District (MCTD). That's only explained in a footnote.
- Eight rows, like "Brooklyn – see New York City", have no rate of their own.
- Rates are printed as fractions, like `8⅜`.

## Tax Bulletin ST-65: which beverages are taxed

- **URL:** https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm
- **Format:** HTML
- **Edition:** issued April 8, 2019, updated October 16, 2026
- **Updated:** whenever the state changes its guidance, not on a set schedule
- **Reliability:** high. It cites the tax law it's based on. The state does warn that a bulletin
  is only accurate as of its date.

What made it hard to extract:

- The rules are sentences, not a table. There are 11 taxable items and 10 exempt ones.
- The conditions are inside the sentences. For example, a fruit drink is taxable under 70%
  juice.
- Some rules depend on who is buying, such as an exempt organization or a store that will
  resell the drink.
