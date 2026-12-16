"""Extract the Publication 718 rate table into data/extracted/pub718_rates.csv.

Run from the repo root:
    .venv/bin/python extract/extract_pub718.py

Rates stay exactly as printed ("8⅜"). transform.py turns them into numbers.
"""

import pathlib

import pandas as pd
import pdfplumber

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_PDF = REPO_ROOT / "data" / "raw" / "pub718.pdf"
OUT_CSV = REPO_ROOT / "data" / "extracted" / "pub718_rates.csv"

COLUMNS = ["jurisdiction", "rate", "reporting_code", "footnote_marker"]


def split_footnote_marker(jurisdiction: str | None) -> tuple[str, str]:
    """Take the * off the front of a name. The * means the MCTD tax applies there."""
    if jurisdiction is None:
        return "", ""
    jurisdiction = jurisdiction.strip()
    if jurisdiction.startswith("*"):
        return jurisdiction[1:], "*"
    return jurisdiction, ""


def resolve_names(
    data_rows: list[list[str | None]], group_start: int
) -> dict[int, str | None]:
    """Match every row in one column group with its place name.

    The PDF puts a county and its cities in one cell ("St. Lawrence – except"
    with "Ogdensburg (city)" under it), so the city's own row comes out with
    no name. This is the bug that lost 18 city names in our first version.
    """
    names = {}
    pending_lines: list[str] = []  # city names waiting for their row
    for row_index, row in enumerate(data_rows):
        jurisdiction, rate, code = row[group_start:group_start + 3]
        if jurisdiction is None and rate is None and code is None:
            continue
        if jurisdiction is not None:
            # the first line belongs to this row, save the rest for the rows below
            lines = jurisdiction.split("\n")
            names[row_index] = lines[0]
            pending_lines.extend(lines[1:])
        elif pending_lines:
            # no name on this row, so it gets the next one we saved
            names[row_index] = pending_lines.pop(0)
        else:
            names[row_index] = None
    # leftover names mean we matched something wrong
    if pending_lines:
        raise ValueError(
            f"{len(pending_lines)} extra jurisdiction line(s) {pending_lines!r} in the "
            f"column starting at {group_start} had no blank-named row to take them — "
            "the PDF's table layout may have changed."
        )
    return names


def extract_rows(table: list[list[str | None]]) -> list[dict[str, str]]:
    # the PDF prints three lists side by side, each with a name, rate and code,
    # so one row of the table holds up to three places. Row 0 is the header.
    data_rows = table[1:]
    group_starts = (0, 3, 6)

    # go down the first list, then the second, then the third
    records = []
    for group_start in group_starts:
        names = resolve_names(data_rows, group_start)
        for row_index, row in enumerate(data_rows):
            jurisdiction, rate, code = row[group_start:group_start + 3]
            # all three are empty, so this is just blank space in the table
            if jurisdiction is None and rate is None and code is None:
                continue
            name = names[row_index]
            # stop instead of saving a place with no name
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
        # one page with one table on it
        table = pdf.pages[0].find_tables()[0].extract()

    records = extract_rows(table)
    df = pd.DataFrame(records, columns=COLUMNS)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"Wrote {len(df)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
