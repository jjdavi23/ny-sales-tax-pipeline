"""Load data/processed/ny_sales_tax.json into the database (Step 19).

Run from the repo root, after store/schema.sql has created empty tables:
    .venv/bin/python store/load.py        (macOS / Linux)
    .venv/Scripts/python store/load.py    (Windows)

Every row goes in with cur.execute(sql, params) and %s placeholders, never by
joining strings into SQL. Parents are inserted before children. Nothing is
committed until every table's count(*) matches the JSON, so the load is
all-or-nothing: any error closes the connection and rolls everything back.
"""

import json
import pathlib

from connect import connect

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
JSON_FILE = REPO_ROOT / "data" / "processed" / "ny_sales_tax.json"


def main() -> None:
    with open(JSON_FILE, encoding="utf-8") as f:
        data = json.load(f)

    jurisdictions = data["jurisdictions"]
    # Parents first: the state and counties, then the cities that point at them.
    jurisdictions = sorted(jurisdictions, key=lambda j: j["county_code"] is not None)
    # One rate_notation row per distinct combined rate.
    notations = {j["rate"]["combined"]: j["rate"]["as_printed"] for j in jurisdictions}
    # MCTD membership is stored once per county (and NYC), not on each city.
    mctd_members = [j["reporting_code"] for j in jurisdictions
                    if j["in_mctd"] and j["county_code"] is None]
    beverage_rules = data["beverage_rules"] + [data["default_rule"]]
    terms = [(term, rule["rule_id"]) for rule in data["beverage_rules"] for term in rule["search_terms"]]

    expected = {
        "source": len(data["sources"]),
        "rate_layer": len(data["rate_layers"]),
        "rate_notation": len(notations),
        "jurisdiction": len(jurisdictions),
        "mctd_member": len(mctd_members),
        "jurisdiction_alias": len(data["aliases"]),
        "beverage_rule": len(beverage_rules),
        "beverage_term": len(terms),
        "purchase_rule": len(data["purchase_rules"]),
    }

    with connect() as conn:
        with conn.cursor() as cur:
            for s in data["sources"]:
                cur.execute(
                    """INSERT INTO source (source_id, title, publisher, url, format, edition,
                                           effective_date, downloaded_on, sha256, scope_note)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                    (s["source_id"], s["title"], s["publisher"], s["url"], s["format"], s["edition"],
                     s["effective_date"], s["downloaded_on"], s["sha256"], s["scope_note"]),
                )

            for layer in data["rate_layers"]:
                cur.execute(
                    "INSERT INTO rate_layer (layer, rate, applies_to, source_id) VALUES (%s, %s, %s, %s)",
                    # str() so psycopg sends an exact decimal, not a float
                    (layer["layer"], str(layer["rate"]), layer["applies_to"], layer["source_id"]),
                )

            for rate, as_printed in notations.items():
                cur.execute("INSERT INTO rate_notation (rate, as_printed) VALUES (%s, %s)",
                            (str(rate), as_printed))

            for j in jurisdictions:
                cur.execute(
                    """INSERT INTO jurisdiction (reporting_code, name, kind, county_code, local_rate, source_id)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (j["reporting_code"], j["name"], j["kind"], j["county_code"],
                     str(j["rate"]["local"]), j["source_id"]),
                )

            for code in mctd_members:
                cur.execute("INSERT INTO mctd_member (reporting_code) VALUES (%s)", (code,))

            for a in data["aliases"]:
                cur.execute(
                    "INSERT INTO jurisdiction_alias (alias, reporting_code, origin) VALUES (%s, %s, %s)",
                    (a["alias"], a["reporting_code"], a["origin"]),
                )

            for r in beverage_rules:
                cur.execute(
                    """INSERT INTO beverage_rule (rule_id, category, taxable, conditions, is_default,
                                                  source_sentence, source_id)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (r["rule_id"], r["category"], r["taxable"], r["conditions"], r["rule_id"] == 0,
                     r["source_sentence"], r["source_id"]),
                )

            for term, rule_id in terms:
                cur.execute("INSERT INTO beverage_term (term, rule_id) VALUES (%s, %s)", (term, rule_id))

            for p in data["purchase_rules"]:
                cur.execute(
                    """INSERT INTO purchase_rule (rule_id, topic, certificate_form, effect,
                                                  source_sentence, source_id)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (p["rule_id"], p["topic"], p["certificate_form"], p["effect"],
                     p["source_sentence"], p["source_id"]),
                )

            # Check every table before committing. The table names come from our
            # own dictionary above, never from user input.
            for table, count in expected.items():
                cur.execute(f"SELECT count(*) FROM {table}")
                actual = cur.fetchone()[0]
                if actual != count:
                    raise ValueError(f"{table} has {actual} rows, but the JSON has {count}")
                print(f"  {table:<20} {actual:>4} rows")

        # connect() never commits for us: "commit, or it never happened."
        conn.commit()
    print(f"Loaded {sum(expected.values())} rows into {len(expected)} tables and committed.")


if __name__ == "__main__":
    main()
