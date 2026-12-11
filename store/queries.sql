-- Sample queries (Step 21).
--     psql "$DATABASE_URL" -f store/queries.sql
-- Each answer is checked by hand against Publication 718 or the bulletin in
-- docs/database.md.

\echo '== 1. A jurisdiction''s rate by name: Yonkers (expected 8.875 = 4 + 4.5 + 0.375, printed 8⅞)'
SELECT reporting_code, name, kind, county_name,
       state_rate, local_rate, mctd_rate, combined_rate, as_printed
FROM jurisdiction_rate
WHERE lower(name) = lower('Yonkers');

\echo '== 2. A borough through its alias: Brooklyn (expected New York City, 8081, 8.875)'
SELECT a.alias, jr.reporting_code, jr.name, jr.combined_rate, jr.as_printed
FROM jurisdiction_alias a
JOIN jurisdiction_rate jr ON jr.reporting_code = a.reporting_code
WHERE lower(a.alias) = lower('Brooklyn');

\echo '== 3. Cities whose rate differs from their county''s (a self-join; expected only Yonkers)'
SELECT city.name AS city, city.combined_rate AS city_rate,
       county.name AS county, county.combined_rate AS county_rate
FROM jurisdiction_rate city
JOIN jurisdiction_rate county ON county.reporting_code = city.county_code
WHERE city.combined_rate <> county.combined_rate;

\echo '== 4. The MCTD jurisdictions and their layers (expected 12 rows)'
SELECT name, kind, state_rate, local_rate, mctd_rate, combined_rate, as_printed
FROM jurisdiction_rate
WHERE in_mctd
ORDER BY combined_rate DESC, name;

\echo '== 5. How many jurisdictions have each combined rate (expected 52 at 8%)'
SELECT combined_rate, as_printed, count(*) AS jurisdictions
FROM jurisdiction_rate
GROUP BY combined_rate, as_printed
ORDER BY combined_rate;

\echo '== 6. Is a product taxable? lemonade vs. milk (expected lemonade taxable, milk exempt)'
SELECT t.term, r.category, r.taxable, r.conditions
FROM beverage_term t
JOIN beverage_rule r ON r.rule_id = t.rule_id
WHERE t.term IN ('lemonade', 'milk')
ORDER BY t.term;

\echo '== 7a. The full lookup: lemonade in Yonkers (expected taxable, 8.875)'
-- LEFT JOIN so a product with no term still returns a row; COALESCE then
-- falls back to the default rule; CASE makes the rate 0 for exempt products.
SELECT jr.name AS jurisdiction,
       jr.combined_rate,
       coalesce(r.category, d.category) AS category,
       coalesce(r.taxable, d.taxable) AS taxable,
       CASE WHEN coalesce(r.taxable, d.taxable) THEN jr.combined_rate ELSE 0 END AS tax_rate
FROM jurisdiction_rate jr
CROSS JOIN (SELECT category, taxable FROM beverage_rule WHERE is_default) d
LEFT JOIN beverage_term t ON t.term = lower('lemonade')
LEFT JOIN beverage_rule r ON r.rule_id = t.rule_id
WHERE lower(jr.name) = lower('Yonkers');

\echo '== 7b. The same lookup for milk in St. Lawrence (expected exempt, 0)'
SELECT jr.name AS jurisdiction,
       jr.combined_rate,
       coalesce(r.category, d.category) AS category,
       coalesce(r.taxable, d.taxable) AS taxable,
       CASE WHEN coalesce(r.taxable, d.taxable) THEN jr.combined_rate ELSE 0 END AS tax_rate
FROM jurisdiction_rate jr
CROSS JOIN (SELECT category, taxable FROM beverage_rule WHERE is_default) d
LEFT JOIN beverage_term t ON t.term = lower('milk')
LEFT JOIN beverage_rule r ON r.rule_id = t.rule_id
WHERE lower(jr.name) = lower('St. Lawrence');

\echo '== 7c. The same lookup for a product that isn''t listed: Miller Lite in Albany (expected the default rule, taxable, 8)'
SELECT jr.name AS jurisdiction,
       jr.combined_rate,
       coalesce(r.category, d.category) AS category,
       coalesce(r.taxable, d.taxable) AS taxable,
       CASE WHEN coalesce(r.taxable, d.taxable) THEN jr.combined_rate ELSE 0 END AS tax_rate
FROM jurisdiction_rate jr
CROSS JOIN (SELECT category, taxable FROM beverage_rule WHERE is_default) d
LEFT JOIN beverage_term t ON t.term = lower('Miller Lite')
LEFT JOIN beverage_rule r ON r.rule_id = t.rule_id
WHERE lower(jr.name) = lower('Albany');
