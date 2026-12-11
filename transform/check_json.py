"""Check data/processed/ny_sales_tax.json against the raw sources (Step 17.1).

Run from the repo root after transform/transform.py:
    .venv/bin/python transform/check_json.py        (macOS / Linux)
    .venv/Scripts/python transform/check_json.py    (Windows)

This deliberately does NOT reuse transform.py's code: it reads the PDF and HTML
in data/raw/ again and checks the JSON against them, so a bug in the transform
can't hide itself. It raises ValueError on the first problem it finds.
"""

import json
import pathlib
import re
import unicodedata
from decimal import Decimal

import pdfplumber
from bs4 import BeautifulSoup

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
JSON_FILE = REPO_ROOT / "data" / "processed" / "ny_sales_tax.json"
RAW_PDF = REPO_ROOT / "data" / "raw" / "pub718.pdf"
RAW_HTML = REPO_ROOT / "data" / "raw" / "beverages_sold_by_food_stores.html"

TOP_LEVEL_KEYS = ["sources", "rate_layers", "jurisdictions", "aliases",
                  "beverage_rules", "default_rule", "purchase_rules"]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def printed_to_decimal(printed: str) -> Decimal:
    """An independent reading of a printed rate, using Unicode's own value for
    each fraction character (unicodedata.numeric('⅜') == 0.375)."""
    whole = "".join(ch for ch in printed if ch.isdigit())
    fraction = "".join(ch for ch in printed if not ch.isdigit())
    value = Decimal(whole)
    if fraction:
        value += Decimal(str(unicodedata.numeric(fraction)))
    return value


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    with open(JSON_FILE, encoding="utf-8") as f:
        data = json.load(f)
    with pdfplumber.open(RAW_PDF) as pdf:
        pdf_text = pdf.pages[0].extract_text()
    with open(RAW_HTML, encoding="utf-8") as f:
        # get_text() with no separator, so a link inside a sentence doesn't
        # gain spaces around it ("Form ST-120 , Resale Certificate .").
        html_text = squash(BeautifulSoup(f, "html.parser").get_text())

    check(list(data) == TOP_LEVEL_KEYS, f"Top-level keys are {list(data)}")
    layers = {layer["layer"]: Decimal(str(layer["rate"])) for layer in data["rate_layers"]}
    check(layers == {"state": Decimal("4"), "mctd": Decimal("0.375")}, f"Rate layers are {layers}")

    # --- Jurisdictions -----------------------------------------------------
    jurisdictions = data["jurisdictions"]
    by_code = {j["reporting_code"]: j for j in jurisdictions}
    check(len(by_code) == len(jurisdictions) == 77, f"{len(jurisdictions)} jurisdictions, expected 77")
    kinds = [j["kind"] for j in jurisdictions]
    check((kinds.count("state"), kinds.count("county"), kinds.count("city")) == (1, 57, 19),
          "Expected 1 state, 57 counties, 19 cities")

    for j in jurisdictions:
        rate = j["rate"]
        star = "*" if j["in_mctd"] else ""
        printed_row = f"{star}{j['name_as_printed']} {rate['as_printed']} {j['reporting_code']}"
        check(printed_row in pdf_text, f"Not found in the PDF: {printed_row!r}")

        combined = Decimal(str(rate["combined"]))
        check(combined == printed_to_decimal(rate["as_printed"]),
              f"{j['name']}: {rate['as_printed']} is not {combined}")
        parts = Decimal(str(rate["state"])) + Decimal(str(rate["local"])) + Decimal(str(rate["mctd"]))
        check(parts == combined, f"{j['name']}: layers add up to {parts}, not {combined}")
        check(Decimal(str(rate["mctd"])) == (layers["mctd"] if j["in_mctd"] else 0),
              f"{j['name']}: MCTD part doesn't match its * marker")
        if j["county_code"] is not None:
            county = by_code.get(j["county_code"])
            check(j["kind"] == "city" and county is not None and county["kind"] == "county",
                  f"{j['name']}: bad county_code {j['county_code']}")
            check(county["in_mctd"] == j["in_mctd"], f"{j['name']}: MCTD differs from its county")

    # --- Aliases: the 8 "see New York City" rows ---------------------------
    pub_aliases = [a for a in data["aliases"] if a["origin"] == "Publication 718"]
    check(len(pub_aliases) == 8, f"{len(pub_aliases)} Publication 718 aliases, expected 8")
    for a in pub_aliases:
        check(f"*{a['alias']} – see New York City" in pdf_text, f"Alias not in the PDF: {a['alias']!r}")
    for a in data["aliases"]:
        check(a["reporting_code"] in by_code, f"Alias {a['alias']!r} points nowhere")
    check(len(jurisdictions) + len(pub_aliases) == 85, "Not all 85 Publication 718 rows are accounted for")

    # --- Rules: every sentence must appear in the bulletin, exactly ---------
    rules = data["beverage_rules"] + [data["default_rule"]] + data["purchase_rules"]
    for r in rules:
        check(bool(r["source_sentence"]), f"Rule {r['rule_id']} has no source sentence")
        check(squash(r["source_sentence"]) in html_text,
              f"Not found in the bulletin: {r['source_sentence'][:60]!r}...")
    beverage_rules = data["beverage_rules"]
    check(len(beverage_rules) == 21, f"{len(beverage_rules)} beverage rules, expected 21")
    check(sum(r["taxable"] for r in beverage_rules) == 11, "Expected 11 taxable beverage rules")
    check(data["default_rule"]["taxable"] is True, "The default rule should be taxable")
    for r in beverage_rules:
        check(all(t == t.lower() for t in r["search_terms"]), f"Rule {r['rule_id']}: terms must be lowercase")

    # --- Sources: checksums match the manifest -------------------------------
    manifest = (REPO_ROOT / "data" / "raw" / "MANIFEST.md").read_text(encoding="utf-8")
    for s in data["sources"]:
        check(s["sha256"] in manifest, f"{s['source_id']}: checksum isn't in MANIFEST.md")

    print("All JSON checks passed:")
    print(f"  77 jurisdictions + 8 aliases = all 85 Publication 718 rows, each found verbatim in the PDF")
    print(f"  every combined rate equals its printed fraction and its state + local + MCTD layers")
    print(f"  every city's county exists and shares its MCTD status")
    print(f"  all {len(rules)} rules' sentences found verbatim in the bulletin")
    print(f"  both source checksums match data/raw/MANIFEST.md")


if __name__ == "__main__":
    main()
