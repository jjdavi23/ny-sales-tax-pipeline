# Raw data manifest

Proof of which edition of each source file we used. If a checksum here doesn't
match the file's current SHA-256, the source has changed since we downloaded it.

| File | Source URL | Download date | SHA-256 |
|---|---|---|---|
| `pub718.pdf` | https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf | 2026-12-03 | `697364430b70f44db8d6a5b89b743afa97d0ebb2daa0d53a728b8c253aa7d127` |
| `beverages_sold_by_food_stores.html` | https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm | 2026-12-03 | `719485c05e7e3205ed973258c2716f0e3fd6b25937f07f97c8f4946103bc5478` |

Regenerate checksums with:

```
shasum -a 256 data/raw/pub718.pdf data/raw/beverages_sold_by_food_stores.html
```
