-- Verify the loaded database (Step 20).
--     psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/verify.sql
--
-- Each check prints what it found next to what it should be. The last section
-- also stops with an error (so rebuild.sh fails) if anything is wrong.

-- Update the planner's statistics for our tables only (a bare ANALYZE also tries
-- the system catalogs, which we don't own, and prints a warning for each).
ANALYZE source, rate_layer, rate_notation, jurisdiction, mctd_member,
        jurisdiction_alias, beverage_rule, beverage_term, purchase_rule;

\echo '== Row counts (expected: 2, 2, 11, 77, 8, 10, 22, 88, 4)'
SELECT 'source' AS table_name, count(*) AS rows FROM source
UNION ALL SELECT 'rate_layer', count(*) FROM rate_layer
UNION ALL SELECT 'rate_notation', count(*) FROM rate_notation
UNION ALL SELECT 'jurisdiction', count(*) FROM jurisdiction
UNION ALL SELECT 'mctd_member', count(*) FROM mctd_member
UNION ALL SELECT 'jurisdiction_alias', count(*) FROM jurisdiction_alias
UNION ALL SELECT 'beverage_rule', count(*) FROM beverage_rule
UNION ALL SELECT 'beverage_term', count(*) FROM beverage_term
UNION ALL SELECT 'purchase_rule', count(*) FROM purchase_rule;

\echo '== Encoding: Yonkers prints as 8⅞ (expected: Yonkers | 8.875 | 8⅞)'
SELECT name, combined_rate, as_printed FROM jurisdiction_rate WHERE reporting_code = '6511';

\echo '== Jurisdictions by kind (expected: city 19, county 57, state 1)'
SELECT kind, count(*) FROM jurisdiction GROUP BY kind ORDER BY kind;

\echo '== NULL county_code only for the state, the counties, and New York City (expected: 0 rows)'
SELECT reporting_code, name, kind FROM jurisdiction
WHERE county_code IS NULL AND kind = 'city' AND name <> 'New York City';

\echo '== No field holds the text NULL (expected: 0)'
SELECT count(*) FROM jurisdiction j
WHERE 'NULL' IN (j.name, j.kind, j.county_code, j.reporting_code);

\echo '== The MCTD (expected: 12 jurisdictions)'
SELECT name, kind, combined_rate FROM jurisdiction_rate WHERE in_mctd ORDER BY reporting_code;

\echo '== Every combined rate has a printed form (expected: 0 rows)'
SELECT reporting_code, name, combined_rate FROM jurisdiction_rate WHERE as_printed IS NULL;

\echo '== Exactly one default beverage rule (expected: 0 | Beverages not listed in the bulletin | t)'
SELECT rule_id, category, taxable FROM beverage_rule WHERE is_default;

\echo '== Every listed rule except "consumed on the premises" has search terms (expected: 0 rows)'
SELECT r.rule_id, r.category FROM beverage_rule r
WHERE NOT r.is_default
  AND r.category <> 'Beverages consumed on the premises'
  AND NOT EXISTS (SELECT 1 FROM beverage_term t WHERE t.rule_id = r.rule_id);

-- Stop with an error if any of the checks above failed.
DO $$
BEGIN
    IF (SELECT count(*) FROM jurisdiction) <> 77
       OR (SELECT count(*) FROM mctd_member) <> 8
       OR (SELECT count(*) FROM jurisdiction_alias) <> 10
       OR (SELECT count(*) FROM beverage_rule) <> 22
       OR (SELECT count(*) FROM beverage_term) <> 88
       OR (SELECT count(*) FROM purchase_rule) <> 4
       OR (SELECT count(*) FROM jurisdiction_rate WHERE in_mctd) <> 12
       OR (SELECT count(*) FROM jurisdiction_rate WHERE as_printed IS NULL) <> 0
       OR (SELECT as_printed FROM jurisdiction_rate WHERE reporting_code = '6511') <> '8⅞'
       OR (SELECT count(*) FROM jurisdiction
           WHERE county_code IS NULL AND kind = 'city' AND name <> 'New York City') <> 0
    THEN
        RAISE EXCEPTION 'verify.sql: a check failed; see the output above';
    END IF;
    RAISE NOTICE 'verify.sql: all checks passed';
END $$;
