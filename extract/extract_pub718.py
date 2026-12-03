"""Extract the Publication 718 rate table into data/extracted/pub718_rates.csv.

Run from the repo root:
    .venv/bin/python extract/extract_pub718.py

Values are kept exactly as printed in the PDF (e.g. unicode fractions like
"8⅜", not decimals) — this is Stage 2 (raw extraction). Interpreting or
converting the data happens later, in Stage 3 (Transform).
"""

import pathlib

import pandas as pd
import pdfplumber

RAW_PDF = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw" / "pub718.pdf"
OUT_CSV = pathlib.Path(__file__).resolve().parent.parent / "data" / "extracted" / "pub718_rates.csv"

COLUMNS = ["jurisdiction", "rate", "reporting_code", "footnote_marker"]


def split_footnote_marker(jurisdiction: str | None) -> tuple[str, str]:
    """Pull a leading '*' (the MCTD-surcharge footnote marker) off a jurisdiction name."""
    if jurisdiction is None:
        return "", ""
    jurisdiction = jurisdiction.strip()
    if jurisdiction.startswith("*"):
        return jurisdiction[1:], "*"
    return jurisdiction, ""


def extract_rows(table: list[list[str | None]]) -> list[dict[str, str]]:
    # The table is printed as three repeated (jurisdiction, rate, code)
    # column-groups side by side, so each physical row holds up to three
    # separate records. Row 0 is the repeated header, so we skip it.
    records = []
    for row in table[1:]:
        for group_start in (0, 3, 6):
            jurisdiction, rate, code = row[group_start:group_start + 3]
            # A group with nothing in any of its three cells is just blank
            # table padding (short columns), not a data row.
            if jurisdiction is None and rate is None and code is None:
                continue
            jurisdiction, footnote_marker = split_footnote_marker(jurisdiction)
            records.append(
                {
                    "jurisdiction": jurisdiction,
                    "rate": (rate or "").strip(),
                    "reporting_code": (code or "").strip(),
                    "footnote_marker": footnote_marker,
                }
            )
    return records


def main() -> None:
    with pdfplumber.open(RAW_PDF) as pdf:
        table = pdf.pages[0].find_tables()[0].extract()

    records = extract_rows(table)
    df = pd.DataFrame(records, columns=COLUMNS)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"Wrote {len(df)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
