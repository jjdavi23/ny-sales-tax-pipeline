"""Extract the beverages bulletin into data/extracted/beverages.csv.

Run from the repo root:
    .venv/bin/python extract/extract_beverages.py

One row per product (from the taxable/nontaxable bullet lists in the
Introduction section) or per rule (one row per paragraph in the sections that
describe a buyer- or transaction-based exemption, e.g. "Exempt purchasers").
Text is copied exactly as printed — no interpretation of conditions or
alcohol/juice thresholds happens here. That happens in Stage 3 (Transform).
"""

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

# These h2 sections describe buyer/transaction rules (e.g. resale
# certificates), not product taxability, and get one row per paragraph.
# Introduction is included for its lead-in paragraphs (the "most beverages
# are taxable" default and the definition of a beverage) — its two product
# bullet lists are still pulled separately by extract_product_rows.
RULE_SECTIONS = {
    "Introduction",
    "Bottle deposits",
    "Exempt purchasers",
    "Purchases for resale",
}

# These h2 sections are cross-references or bibliography, not tax rules.
SKIPPED_SECTIONS = {
    "Coupons and food stamps",
    "References and other useful information",
}


def get_text(tag) -> str:
    """Get a tag's text, collapsing whitespace instead of inserting a space
    between adjacent tags (e.g. "<em>Yoo-hoo</em>&#174;" has no space in the
    source, but joining child strings with " " invents one anyway, and
    produces "Yoo-hoo ®" and "Form ST-120 ,")."""
    return re.sub(r"\s+", " ", tag.get_text()).strip()


def extract_product_rows(soup: BeautifulSoup) -> list[dict[str, str]]:
    rows = []
    for ul in soup.find_all("ul"):
        # Each product list sits in its own <tr><td><ul>...</ul></td></tr>,
        # with the "Taxable/Nontaxable beverages include:" label in a <strong>
        # tag in the preceding <tr> of the same <table>.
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
            continue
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
    rows = []
    for h2 in soup.find_all("h2"):
        heading = h2.get_text(strip=True)
        if heading not in RULE_SECTIONS:
            continue
        for p in h2.find_all_next("p"):
            # Stop once we hit the next section's heading.
            if p.find_previous_sibling("h2") is not h2:
                break
            text = get_text(p)
            if not text:
                continue
            # Every NY tax bulletin ends with this standard disclaimer
            # paragraph. It happens to sit right before the "References"
            # heading with no h2 of its own, so without this check it would
            # get misattributed to whichever rule section precedes it.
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
