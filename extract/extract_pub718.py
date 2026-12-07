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


def resolve_names(data_rows: list[list[str | None]], group_start: int) -> dict[int, str | None]:
    """Assign a name to every non-blank cell in one column group.

    pdfplumber merges a multi-line jurisdiction cell (e.g. a county "except"
    line plus several exception cities) into a single cell attached to the
    first of several physical rows, leaving the rest of those rows with a
    blank jurisdiction but their own real rate/code. Walking the column
    top to bottom and handing out each extra line, in order, to the next
    blank-named row undoes that merge.
    """
    names = {}
    pending_lines: list[str] = []
    for row_index, row in enumerate(data_rows):
        jurisdiction, rate, code = row[group_start:group_start + 3]
        if jurisdiction is None and rate is None and code is None:
            continue
        if jurisdiction is not None:
            lines = jurisdiction.split("\n")
            names[row_index] = lines[0]
            pending_lines.extend(lines[1:])
        elif pending_lines:
            names[row_index] = pending_lines.pop(0)
        else:
            names[row_index] = None
    if pending_lines:
        raise ValueError(
            f"{len(pending_lines)} extra jurisdiction line(s) {pending_lines!r} in the "
            f"column starting at {group_start} had no blank-named row to take them — "
            "the PDF's table layout may have changed."
        )
    return names


def extract_rows(table: list[list[str | None]]) -> list[dict[str, str]]:
    # The table is printed as three repeated (jurisdiction, rate, code)
    # column-groups side by side, so each physical row holds up to three
    # separate records. Row 0 is the repeated header, so we skip it.
    data_rows = table[1:]
    group_starts = (0, 3, 6)

    # Reading order: all of column 1 top to bottom, then column 2, then
    # column 3 — not interleaved row by row the way the PDF prints them.
    records = []
    for group_start in group_starts:
        names = resolve_names(data_rows, group_start)
        for row_index, row in enumerate(data_rows):
            jurisdiction, rate, code = row[group_start:group_start + 3]
            # A group with nothing in any of its three cells is just blank
            # table padding (short columns), not a data row.
            if jurisdiction is None and rate is None and code is None:
                continue
            name = names[row_index]
            if name is None or not name.strip():
                raise ValueError(
                    f"No jurisdiction name for rate={rate!r}, reporting_code={code!r} "
                    f"(table row {row_index}, column starting at {group_start}). "
                    "A blank-named row showed up with no preceding multi-line cell "
                    "to supply its name — the PDF's table layout may have changed."
                )
            name, footnote_marker = split_footnote_marker(name)
            records.append(
                {
                    "jurisdiction": name,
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
