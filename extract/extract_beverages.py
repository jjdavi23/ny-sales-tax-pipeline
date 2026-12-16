"""Extract the beverages bulletin into data/extracted/beverages.csv.

Run from the repo root:
    .venv/bin/python extract/extract_beverages.py"""


import pathlib
import re

import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_HTML = REPO_ROOT / "data" / "raw" / "beverages_sold_by_food_stores.html"
OUT_CSV = REPO_ROOT / "data" / "extracted" / "beverages.csv"

COLUMNS = [
    "section_heading",
    "product",
    "taxable_or_exempt",
    "conditions",
    "original_sentence",
]

# sections written as paragraphs, we save one row per paragraph
# (the two product lists in the Introduction are handled separately)
RULE_SECTIONS = {
    "Introduction",
    "Bottle deposits",
    "Exempt purchasers",
    "Purchases for resale",
}

# these are just links and references, there are no tax rules in them
SKIPPED_SECTIONS = {
    "Coupons and food stamps",
    "References and other useful information",
}


def get_text(tag) -> str:
    """Get a tag's text with the extra whitespace cleaned up."""
    # don't use get_text(" ") here, it adds spaces that aren't on the page ("Yoo-hoo ®")
    return re.sub(r"\s+", " ", tag.get_text()).strip()


def extract_product_rows(soup: BeautifulSoup) -> list[dict[str, str]]:
    """One row for each bullet in the taxable and nontaxable lists."""
    rows = []
    for ul in soup.find_all("ul"):
        # the lists are inside a table, and the bold text in that table
        # tells us which list we're looking at
        table = ul.find_parent("table")
        strong = table.find("strong") if table else None
        if strong is None:
            continue
        lead_in_text = strong.get_text(strip=True)
        if lead_in_text == "Taxable beverages include:":
            label = "Taxable"
        elif lead_in_text == "Nontaxable beverages include:":
            label = "Nontaxable"
        else:
            continue  # some other list, not one of ours
        for li in ul.find_all("li", recursive=False):
            text = get_text(li)
            rows.append(
                {
                    "section_heading": "Introduction",
                    "product": text,
                    "taxable_or_exempt": label,
                    "conditions": "",
                    "original_sentence": text,
                }
            )
    return rows


def extract_rule_rows(soup: BeautifulSoup) -> list[dict[str, str]]:
    """One row for each paragraph in the sections we care about."""
    rows = []
    for h2 in soup.find_all("h2"):
        heading = h2.get_text(strip=True)
        if heading not in RULE_SECTIONS:
            continue
        for p in h2.find_all_next("p"):
            # stop when we reach the next section
            if p.find_previous_sibling("h2") is not h2:
                break
            text = get_text(p)
            if not text:
                continue
            # every bulletin ends with this disclaimer, it isn't a tax rule
            if text.startswith("Note: A Tax Bulletin is an informational document"):
                continue
            rows.append(
                {
                    "section_heading": heading,
                    "product": "",
                    "taxable_or_exempt": "",
                    "conditions": "",
                    "original_sentence": text,
                }
            )
    return rows


def main() -> None:
    with open(RAW_HTML, encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    rows = extract_product_rows(soup) + extract_rule_rows(soup)
    df = pd.DataFrame(rows, columns=COLUMNS)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"Wrote {len(df)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
