"""Look up sales tax rates and beverage rules (Step 21), in the style of class
get_supplier_info.py. Week 3's FastAPI endpoints call these functions.

Run from the repo root to try the use-model examples and time them:
    .venv/bin/python store/lookup.py        (macOS / Linux)
    .venv/Scripts/python store/lookup.py    (Windows)

Every function returns a list of dicts (one per row). FastAPI turns those into
JSON itself, so the functions don't call json.dumps; only the __main__ block
below does, to print them. User input only ever reaches the database as a %s
parameter, never pasted into the SQL (the "BAD!!!!" example from class).
"""

import json
import time
from decimal import Decimal

from psycopg.rows import dict_row

from connect import connect

# Exact matches win; if there are none, fall back to partial matches. A name can
# match several jurisdictions (Oneida, Oswego), and a product several rules
# ("juice"); every match is returned. A product with no match at all gets the
# default rule. See docs/use-model.md.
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
    """'%text%' for a partial match, with LIKE's own wildcards (% and _) in the
    user's text escaped, so typing '%' can't match everything."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + escaped + "%"


def _plain(rows: list[dict]) -> list[dict]:
    """numeric columns come back as Decimal, which json.dumps can't handle
    (books guide Part 13). Every rate is a multiple of 1/8, so float is exact."""
    return [{k: float(v) if isinstance(v, Decimal) else v for k, v in row.items()} for row in rows]


def _run(query: str, params: dict | None = None) -> list[dict]:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params)
            rs: list[dict] = []
            for row in cur:
                rs.append(row)
    return _plain(rs)


def get_tax(product: str, jurisdiction: str) -> list[dict]:
    """The sales tax on a product in a jurisdiction: one row per matching
    (jurisdiction, rule) pair. An empty list means no jurisdiction matched."""
    product = product.strip().lower()
    jurisdiction = jurisdiction.strip().lower()
    return _run(TAX_QUERY, {
        "product": product,
        "product_like": _like_pattern(product),
        "jurisdiction": jurisdiction,
        "jurisdiction_like": _like_pattern(jurisdiction),
    })


def find_jurisdictions(name: str) -> list[dict]:
    """Every jurisdiction matching a name or alias, with its rate layers."""
    name = name.strip().lower()
    return _run(JURISDICTION_QUERY, {"name": name, "name_like": _like_pattern(name)})


def list_beverage_rules() -> list[dict]:
    """Every beverage category with its search terms, so users can see what to type."""
    return _run(RULES_QUERY)


def list_purchase_rules() -> list[dict]:
    """The rules that depend on who is buying (shown as notes, never applied)."""
    return _run(PURCHASE_RULES_QUERY)


if __name__ == "__main__":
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
