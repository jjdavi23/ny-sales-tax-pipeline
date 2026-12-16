"""Look up tax rates and drink rules in the database. The API calls these functions.

Run from the repo root to try some examples and time them:
    .venv/bin/python store/lookup.py

What the user types is always passed as a parameter, never pasted into the SQL.
"""

import json
import time
from decimal import Decimal

from psycopg.rows import dict_row

from connect import connect

# j finds the places and r finds the drink rules. Both try an exact match first,
# then a partial one. If no drink matches we use the default rule (taxable).
# The CROSS JOIN pairs every place with every rule, because "Oneida" is two
# places and "juice" is three rules.
TAX_QUERY = """
WITH j_exact AS (
    SELECT reporting_code FROM jurisdiction WHERE lower(name) = %(jurisdiction)s
    UNION
    SELECT reporting_code FROM jurisdiction_alias WHERE lower(alias) = %(jurisdiction)s
), j_partial AS (
    SELECT reporting_code FROM jurisdiction WHERE lower(name) LIKE %(jurisdiction_like)s
    UNION
    SELECT reporting_code FROM jurisdiction_alias WHERE lower(alias) LIKE %(jurisdiction_like)s
), j AS (
    SELECT reporting_code FROM j_exact
    UNION
    SELECT reporting_code FROM j_partial WHERE NOT EXISTS (SELECT 1 FROM j_exact)
), r_exact AS (
    SELECT rule_id, 'exact' AS matched_by FROM beverage_term WHERE term = %(product)s
), r_partial AS (
    SELECT DISTINCT rule_id, 'partial' AS matched_by FROM beverage_term WHERE term LIKE %(product_like)s
), r AS (
    SELECT rule_id, matched_by FROM r_exact
    UNION
    SELECT rule_id, matched_by FROM r_partial WHERE NOT EXISTS (SELECT 1 FROM r_exact)
    UNION
    SELECT rule_id, 'default' FROM beverage_rule
    WHERE is_default
      AND NOT EXISTS (SELECT 1 FROM r_exact)
      AND NOT EXISTS (SELECT 1 FROM r_partial)
)
SELECT jr.reporting_code,
       jr.name AS jurisdiction,
       jr.kind,
       jr.county_name,
       jr.state_rate,
       jr.local_rate,
       jr.mctd_rate,
       jr.combined_rate,
       jr.as_printed AS combined_rate_as_printed,
       br.category,
       br.taxable,
       br.conditions,
       r.matched_by,
       CASE WHEN br.taxable THEN jr.combined_rate ELSE 0 END AS tax_rate,
       br.source_sentence
FROM j
JOIN jurisdiction_rate jr ON jr.reporting_code = j.reporting_code
CROSS JOIN r
JOIN beverage_rule br ON br.rule_id = r.rule_id
ORDER BY jr.reporting_code, br.rule_id
"""

# the same place search as above, without the drink part
JURISDICTION_QUERY = """
WITH j_exact AS (
    SELECT reporting_code FROM jurisdiction WHERE lower(name) = %(name)s
    UNION
    SELECT reporting_code FROM jurisdiction_alias WHERE lower(alias) = %(name)s
), j_partial AS (
    SELECT reporting_code FROM jurisdiction WHERE lower(name) LIKE %(name_like)s
    UNION
    SELECT reporting_code FROM jurisdiction_alias WHERE lower(alias) LIKE %(name_like)s
)
SELECT jr.reporting_code, jr.name, jr.kind, jr.county_name, jr.in_mctd,
       jr.state_rate, jr.local_rate, jr.mctd_rate, jr.combined_rate,
       jr.as_printed AS combined_rate_as_printed
FROM jurisdiction_rate jr
WHERE jr.reporting_code IN (SELECT reporting_code FROM j_exact)
   OR (NOT EXISTS (SELECT 1 FROM j_exact)
       AND jr.reporting_code IN (SELECT reporting_code FROM j_partial))
ORDER BY jr.reporting_code
"""

# array_agg puts all of a rule's search words into one list
RULES_QUERY = """
SELECT r.rule_id, r.category, r.taxable, r.conditions, r.is_default,
       coalesce(array_agg(t.term ORDER BY t.term) FILTER (WHERE t.term IS NOT NULL),
                '{}') AS search_terms,
       r.source_sentence
FROM beverage_rule r
LEFT JOIN beverage_term t ON t.rule_id = r.rule_id
GROUP BY r.rule_id
ORDER BY r.rule_id
"""

PURCHASE_RULES_QUERY = """
SELECT rule_id, topic, certificate_form, effect, source_sentence
FROM purchase_rule
ORDER BY rule_id
"""


def _like_pattern(text: str) -> str:
    """Wrap the text in % signs so LIKE finds partial matches."""
    # % and _ mean "anything" in LIKE, so escape them or typing % would match every row
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + escaped + "%"


def _plain(rows: list[dict]) -> list[dict]:
    """Turn Decimals into floats, because JSON can't store a Decimal."""
    # our rates are all eighths, so a float holds them exactly
    return [{k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()} for row in rows]


def _run(query: str, params: dict | None = None) -> list[dict]:
    """Run one query and return the rows as a list of dicts."""
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            rs: list[dict] = []
            for row in cur:
                rs.append(row)
    return _plain(rs)


def get_tax(product: str, jurisdiction: str) -> list[dict]:
    """The tax on a drink in a place. An empty list means no place matched."""
    product = product.strip().lower()
    jurisdiction = jurisdiction.strip().lower()
    return _run(TAX_QUERY, {
        "product": product,
        "product_like": _like_pattern(product),
        "jurisdiction": jurisdiction,
        "jurisdiction_like": _like_pattern(jurisdiction),
    })


def find_jurisdictions(name: str) -> list[dict]:
    """Every place that matches a name, with the parts of its rate."""
    name = name.strip().lower()
    return _run(JURISDICTION_QUERY, {"name": name, "name_like": _like_pattern(name)})


def list_beverage_rules() -> list[dict]:
    """Every drink rule and the words that find it."""
    return _run(RULES_QUERY)


def list_purchase_rules() -> list[dict]:
    """Rules about who is buying. We can't know that, so the lookup never uses them."""
    return _run(PURCHASE_RULES_QUERY)


if __name__ == "__main__":
    # one example of each case: taxable, exempt, alias, several matches, not listed
    examples = [
        ("lemonade", "Yonkers"),
        ("milk", "St. Lawrence"),
        ("cola", "Brooklyn"),
        ("lemonade", "Saint Lawrence"),
        ("juice", "Albany"),
        ("Miller Lite", "Albany"),
        ("lemonade", "Oneida"),
    ]
    for product, place in examples:
        start = time.perf_counter()
        rows = get_tax(product, place)
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"\n== get_tax({product!r}, {place!r}): {len(rows)} row(s) in {elapsed_ms:.0f} ms")
        for row in rows:
            print(f"   {row['jurisdiction']} ({row['reporting_code']}): {row['category']} "
                  f"[{row['matched_by']}] -> {'taxable' if row['taxable'] else 'EXEMPT'}, {row['tax_rate']}%")

    print("\n== find_jurisdictions('new york')")
    print(json.dumps(find_jurisdictions("new york"), indent=4, ensure_ascii=False))
    print(f"\n== list_beverage_rules(): {len(list_beverage_rules())} rules")
    print(f"== list_purchase_rules(): {len(list_purchase_rules())} rules")
