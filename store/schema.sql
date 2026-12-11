-- Create the tables for the NY sales tax database (Step 18).
-- The design, and why, is in docs/schema.md and docs/normalization.md.
--
-- The owner runs it from the repo root:
--     psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f store/schema.sql
-- then loads the data with store/load.py.
--
-- Running it again starts over: every table is dropped and created empty.

-- 1. Drop everything, children before parents ---------------------------------

DROP VIEW IF EXISTS jurisdiction_rate;
DROP TABLE IF EXISTS beverage_term;
DROP TABLE IF EXISTS beverage_rule;
DROP TABLE IF EXISTS purchase_rule;
DROP TABLE IF EXISTS jurisdiction_alias;
DROP TABLE IF EXISTS mctd_member;
DROP TABLE IF EXISTS jurisdiction;
DROP TABLE IF EXISTS rate_notation;
DROP TABLE IF EXISTS rate_layer;
DROP TABLE IF EXISTS source;

-- 2. Create the tables, parents before children --------------------------------

-- The two documents everything came from.
CREATE TABLE source (
    source_id       varchar(10)  PRIMARY KEY,
    title           varchar(120) NOT NULL,
    publisher       varchar(80)  NOT NULL,
    url             varchar(200) NOT NULL UNIQUE,
    format          varchar(4)   NOT NULL CHECK (format IN ('PDF', 'HTML')),
    edition         varchar(60)  NOT NULL,
    effective_date  date,
    downloaded_on   date         NOT NULL,
    sha256          char(64)     NOT NULL UNIQUE CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    scope_note      text
);

-- The layers every combined rate is built from: the 4% state rate and the
-- 3/8% MCTD surcharge. Stored once, not on every jurisdiction.
CREATE TABLE rate_layer (
    layer       varchar(5)   PRIMARY KEY CHECK (layer IN ('state', 'mctd')),
    rate        numeric(5,3) NOT NULL CHECK (rate > 0),
    applies_to  text         NOT NULL,
    source_id   varchar(10)  NOT NULL REFERENCES source (source_id)
);

-- How Publication 718 prints each combined rate (8.875 -> '8⅞').
CREATE TABLE rate_notation (
    rate        numeric(5,3) PRIMARY KEY,
    as_printed  varchar(6)   NOT NULL UNIQUE
);

-- Every place with its own reporting code. Names repeat (Oneida, Oswego), so
-- the reporting code is the key. A city points at the county it's in.
CREATE TABLE jurisdiction (
    reporting_code  varchar(4)   PRIMARY KEY CHECK (reporting_code ~ '^[0-9]{4}$'),
    name            varchar(40)  NOT NULL,
    kind            varchar(6)   NOT NULL CHECK (kind IN ('state', 'county', 'city')),
    county_code     varchar(4)   REFERENCES jurisdiction (reporting_code),
    local_rate      numeric(5,3) NOT NULL CHECK (local_rate BETWEEN 0 AND 5),
    source_id       varchar(10)  NOT NULL REFERENCES source (source_id),
    CHECK (county_code IS NULL OR kind = 'city')
);

-- The counties (and New York City) in the Metropolitan Commuter Transportation
-- District. A city is in the MCTD when its county is.
CREATE TABLE mctd_member (
    reporting_code  varchar(4) PRIMARY KEY REFERENCES jurisdiction (reporting_code)
);

-- Other names for a jurisdiction: Publication 718's "see New York City" rows,
-- and spelling variants from our use model.
CREATE TABLE jurisdiction_alias (
    alias           varchar(40) PRIMARY KEY,
    reporting_code  varchar(4)  NOT NULL REFERENCES jurisdiction (reporting_code),
    origin          varchar(20) NOT NULL CHECK (origin IN ('Publication 718', 'spelling variant'))
);

-- The bulletin's taxable and nontaxable categories, plus the default rule
-- (rule 0) for beverages it doesn't list.
CREATE TABLE beverage_rule (
    rule_id          smallint    PRIMARY KEY CHECK (rule_id >= 0),
    category         varchar(60) NOT NULL UNIQUE,
    taxable          boolean     NOT NULL,
    conditions       text,
    is_default       boolean     NOT NULL DEFAULT false,
    source_sentence  text        NOT NULL,
    source_id        varchar(10) NOT NULL REFERENCES source (source_id)
);

-- What a user might type for each rule. One term can belong to several rules
-- ("juice", "coffee"), so the key is the pair.
CREATE TABLE beverage_term (
    term     varchar(40) NOT NULL CHECK (term = lower(term)),
    rule_id  smallint    NOT NULL REFERENCES beverage_rule (rule_id),
    PRIMARY KEY (term, rule_id)
);

-- Rules about who is buying, not what: bottle deposits, exempt organizations,
-- purchases for resale.
CREATE TABLE purchase_rule (
    rule_id           smallint    PRIMARY KEY CHECK (rule_id >= 1),
    topic             varchar(40) NOT NULL,
    certificate_form  varchar(10),
    effect            text        NOT NULL,
    source_sentence   text        NOT NULL,
    source_id         varchar(10) NOT NULL REFERENCES source (source_id)
);

-- 3. Indexes for the columns we search by name (Nov 9) --------------------------

CREATE INDEX jurisdiction_lower_name_idx ON jurisdiction (lower(name));
CREATE UNIQUE INDEX jurisdiction_alias_lower_alias_idx ON jurisdiction_alias (lower(alias));
-- Only one rule may be the default.
CREATE UNIQUE INDEX beverage_rule_one_default_idx ON beverage_rule (is_default) WHERE is_default;

-- 4. The tiered rate, rebuilt from its layers -------------------------------------

-- combined = state 4% + local + 3/8% if the place, or its county, is in the MCTD.
CREATE VIEW jurisdiction_rate AS
SELECT j.reporting_code,
       j.name,
       j.kind,
       j.county_code,
       c.name AS county_name,
       (m.reporting_code IS NOT NULL) AS in_mctd,
       s.rate AS state_rate,
       j.local_rate,
       CASE WHEN m.reporting_code IS NOT NULL THEN t.rate ELSE 0 END AS mctd_rate,
       s.rate + j.local_rate
           + CASE WHEN m.reporting_code IS NOT NULL THEN t.rate ELSE 0 END AS combined_rate,
       n.as_printed
FROM jurisdiction j
CROSS JOIN (SELECT rate FROM rate_layer WHERE layer = 'state') s
CROSS JOIN (SELECT rate FROM rate_layer WHERE layer = 'mctd') t
LEFT JOIN jurisdiction c ON c.reporting_code = j.county_code
LEFT JOIN mctd_member m ON m.reporting_code = coalesce(j.county_code, j.reporting_code)
LEFT JOIN rate_notation n
       ON n.rate = s.rate + j.local_rate
                 + CASE WHEN m.reporting_code IS NOT NULL THEN t.rate ELSE 0 END;

-- 5. Grants, last, because dropping a table throws its grants away ------------------

GRANT SELECT ON source, rate_layer, rate_notation, jurisdiction, mctd_member,
                jurisdiction_alias, beverage_rule, beverage_term, purchase_rule,
                jurisdiction_rate
      TO jlaff23, sboad24, ehar;
