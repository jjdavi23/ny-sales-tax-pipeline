#!/bin/bash
# Check the API against the database (Step 25.1).
#
#     serve/check_api.sh                         # the API running on this laptop
#     serve/check_api.sh http://<VM IP>:8000     # the API on the VM (Step 27.5)
#
# For each question in store/queries.sql, this asks psql and the API the same
# thing, writes both answers as the same kind of plain-text lines (fields
# separated by |, the way `psql -A -t` prints them), and compares the two.
# Any difference is a bug. The API has to be running already:
#
#     .venv/bin/uvicorn serve.app:app --reload
#
# The API has no "list everything" endpoint, so for questions 3-5 we ask the API
# about each place psql names. Question 5 does that for all 77 jurisdictions,
# so it also checks every jurisdiction's rate layers, not just the counts.
set -e
set -o pipefail   # a failed curl inside a pipe fails the whole pipe

cd "$(dirname "$0")/.."
API=${1:-http://127.0.0.1:8000}

if [ ! -f .env ]; then
    echo "No .env file: copy .env.example to .env and fill in your login." >&2
    exit 1
fi
source .env

# The venv's Python is .venv/bin/python on macOS and Linux, and
# .venv/Scripts/python in Git Bash on Windows.
if [ -x .venv/bin/python ]; then
    PYTHON=.venv/bin/python
else
    PYTHON=.venv/Scripts/python
fi
export PYTHONIOENCODING=utf-8 PGCLIENTENCODING=UTF8

# Ask psql: -A -t prints one line per row, fields separated by |, no headers.
# trim_scale() prints 4.000 as 4, the same way the API's numbers are printed below.
# Any extra arguments are passed to psql, e.g. -v product=milk, and the query
# uses them as :'product'. psql quotes those values itself, like %s in Python,
# so we never paste text into the SQL (the "BAD!!!!" example from class).
sql() {
    local query=$1
    shift
    psql "$DATABASE_URL" -X -q -A -t -v ON_ERROR_STOP=1 "$@" <<< "$query"
}

# Ask the API: GET a path, with any extra arguments as query parameters.
# --data-urlencode turns "St. Lawrence" into St.%20Lawrence; -f fails on a 4xx/5xx.
api() {
    local path=$1
    shift
    curl -s -f -G "$API$path" "$@" < /dev/null
}

# Print the chosen fields of each row in the API's "data", separated by |,
# the way psql prints them: true/false as t/f, null as nothing, 4.0 as 4.
pick() {
    "$PYTHON" -c '
import json, sys
def text(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "t" if v else "f"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)
for row in json.load(sys.stdin)["data"]:
    print("|".join(text(row[f]) for f in sys.argv[1:]))
' "$@"
}

FAILED=0
check() {   # check "title" "psql's answer" "the API's answer"
    if [ "$2" == "$3" ]; then
        echo "PASS  $1"
    else
        echo "FAIL  $1   (< psql, > API)"
        diff <(echo "$2") <(echo "$3") | sed 's/^/      /' || true
        FAILED=$((FAILED + 1))
    fi
}

if ! api /beverages > /dev/null; then
    echo "The API isn't answering at $API. Start it with:" >&2
    echo "    .venv/bin/uvicorn serve.app:app --reload" >&2
    exit 1
fi
echo "Comparing the API at $API with psql"
echo

# 1. A jurisdiction's rate by name.
check "1. Yonkers by name" \
    "$(sql "SELECT reporting_code, name, kind, county_name, trim_scale(state_rate),
                   trim_scale(local_rate), trim_scale(mctd_rate), trim_scale(combined_rate), as_printed
            FROM jurisdiction_rate WHERE lower(name) = lower('Yonkers') ORDER BY reporting_code")" \
    "$(api /jurisdictions --data-urlencode "name=Yonkers" \
        | pick reporting_code name kind county_name state_rate local_rate mctd_rate combined_rate combined_rate_as_printed)"

# 2. A borough through its alias.
check "2. Brooklyn through its alias" \
    "$(sql "SELECT jr.reporting_code, jr.name, trim_scale(jr.combined_rate), jr.as_printed
            FROM jurisdiction_alias a JOIN jurisdiction_rate jr ON jr.reporting_code = a.reporting_code
            WHERE lower(a.alias) = lower('Brooklyn')")" \
    "$(api /jurisdictions --data-urlencode "name=Brooklyn" \
        | pick reporting_code name combined_rate combined_rate_as_printed)"

# 3. Cities whose rate differs from their county's: ask the API for each city
#    and its county, and compare the rates it gives.
EXPECTED=$(sql "SELECT city.name, trim_scale(city.combined_rate), county.name, trim_scale(county.combined_rate)
                FROM jurisdiction_rate city
                JOIN jurisdiction_rate county ON county.reporting_code = city.county_code
                WHERE city.combined_rate <> county.combined_rate ORDER BY city.name")
ACTUAL=$(while IFS='|' read -r city _ county _; do
    echo "$(api /jurisdictions --data-urlencode "name=$city" | pick name combined_rate county_name)|$(
            api /jurisdictions --data-urlencode "name=$county" | pick combined_rate)"
done <<< "$EXPECTED")
check "3. Cities whose rate differs from their county's" "$EXPECTED" "$ACTUAL"

# 4. The MCTD jurisdictions and their layers: ask the API for each one.
EXPECTED=$(sql "SELECT name, kind, trim_scale(state_rate), trim_scale(local_rate), trim_scale(mctd_rate),
                       trim_scale(combined_rate), as_printed, in_mctd
                FROM jurisdiction_rate WHERE in_mctd ORDER BY combined_rate DESC, name")
ACTUAL=$(while IFS='|' read -r name _; do
    api /jurisdictions --data-urlencode "name=$name" \
        | pick name kind state_rate local_rate mctd_rate combined_rate combined_rate_as_printed in_mctd
done <<< "$EXPECTED")
check "4. The 12 MCTD jurisdictions and their layers" "$EXPECTED" "$ACTUAL"

# 5. How many jurisdictions have each rate: ask the API for every jurisdiction
#    by name (Oneida and Oswego each return both places, so drop the repeats),
#    then count the rates. LC_ALL=C makes both sides sort the same way.
ALL_SQL=$(sql "SELECT reporting_code, name, kind, county_name, trim_scale(state_rate), trim_scale(local_rate),
                      trim_scale(mctd_rate), trim_scale(combined_rate), as_printed, in_mctd
               FROM jurisdiction_rate" | LC_ALL=C sort)
ALL_API=$(sql "SELECT DISTINCT name FROM jurisdiction" | while IFS= read -r name; do
    api /jurisdictions --data-urlencode "name=$name" \
        | pick reporting_code name kind county_name state_rate local_rate mctd_rate combined_rate combined_rate_as_printed in_mctd
done | LC_ALL=C sort -u)
check "5a. Every jurisdiction's rate layers ($(echo "$ALL_SQL" | wc -l | tr -d ' ') rows)" "$ALL_SQL" "$ALL_API"
check "5b. How many jurisdictions have each rate" \
    "$(sql "SELECT trim_scale(combined_rate), as_printed, count(*) FROM jurisdiction_rate
            GROUP BY combined_rate, as_printed ORDER BY combined_rate")" \
    "$(echo "$ALL_API" | cut -d'|' -f8,9 | LC_ALL=C sort | uniq -c \
        | awk '{print $2 "|" $1}' | LC_ALL=C sort -t'|' -k1,1g)"

# 6. Is a product taxable? Any jurisdiction will do; the rule is the same everywhere.
check "6. Lemonade vs. milk" \
    "$(sql "SELECT t.term, r.category, r.taxable, r.conditions
            FROM beverage_term t JOIN beverage_rule r ON r.rule_id = t.rule_id
            WHERE t.term IN ('lemonade', 'milk') ORDER BY t.term")" \
    "$(for product in lemonade milk; do
        echo "$product|$(api /tax --data-urlencode "product=$product" --data-urlencode "jurisdiction=Albany" \
            | pick category taxable conditions)"
    done)"

# 7. The full lookup: the same LEFT JOIN + COALESCE + CASE query as store/queries.sql.
lookup_sql() {   # lookup_sql product jurisdiction
    sql "SELECT jr.name, trim_scale(jr.combined_rate), coalesce(r.category, d.category),
                coalesce(r.taxable, d.taxable),
                trim_scale(CASE WHEN coalesce(r.taxable, d.taxable) THEN jr.combined_rate ELSE 0 END)
         FROM jurisdiction_rate jr
         CROSS JOIN (SELECT category, taxable FROM beverage_rule WHERE is_default) d
         LEFT JOIN beverage_term t ON t.term = lower(:'product')
         LEFT JOIN beverage_rule r ON r.rule_id = t.rule_id
         WHERE lower(jr.name) = lower(:'place')" -v product="$1" -v place="$2"
}
lookup_api() {   # lookup_api product jurisdiction
    api /tax --data-urlencode "product=$1" --data-urlencode "jurisdiction=$2" \
        | pick jurisdiction combined_rate category taxable tax_rate
}
check "7a. Lemonade in Yonkers (taxable)"      "$(lookup_sql lemonade Yonkers)"        "$(lookup_api lemonade Yonkers)"
check "7b. Milk in St. Lawrence (exempt)"      "$(lookup_sql milk 'St. Lawrence')"     "$(lookup_api milk 'St. Lawrence')"
check "7c. Miller Lite in Albany (default)"    "$(lookup_sql 'Miller Lite' Albany)"    "$(lookup_api 'Miller Lite' Albany)"

# Step 25.3: SQL injection inputs, starting with the one from class (':--).
# Every input reaches the database as a %s parameter, so each of these is just
# text that matches nothing: as a product it gets the default rule, and as a
# place it gets 404. % and _ are LIKE's wildcards; lookup.py escapes them, so
# they can't match everything either. Afterwards the tables must be untouched.
#
# Some networks (SLU's campus network, for one) drop requests whose URL looks like
# SQL injection before they ever reach the API, so curl gets no response at all
# (status 000). That says nothing about our API, so those tries are counted as
# "dropped by the network" and skipped, not failed. A wrong answer or a 500 still fails.
DROPPED=0
attack_checks() {   # attack_checks "title" expected path name-of-the-attacked-parameter [other parameters...]
    local title=$1 expected=$2 path=$3 param=$4
    shift 4
    local want="" got="" response status body attack tested=0
    for attack in "${ATTACKS[@]}"; do
        response=$(curl -s -G -w $'\n%{http_code}' "$API$path" --data-urlencode "$param=$attack" "$@" < /dev/null || true)
        status=${response##*$'\n'}
        body=${response%$'\n'*}
        if [ "$status" == "000" ]; then
            DROPPED=$((DROPPED + 1))
            continue
        fi
        tested=$((tested + 1))
        want+="$expected"$'\n'
        if [ "$expected" == "404" ]; then
            got+="$status"$'\n'
        else
            got+="$(echo "$body" | pick jurisdiction matched_by 2>/dev/null || echo "HTTP $status")"$'\n'
        fi
    done
    check "$title ($tested of ${#ATTACKS[@]} tries reached the API)" "$want" "$got"
}
ATTACKS=("':--" "' OR '1'='1" "'; DROP TABLE jurisdiction; --" "%" "_")
ROWS_BEFORE=$(sql "SELECT (SELECT count(*) FROM jurisdiction) || ' jurisdictions, '
                       || (SELECT count(*) FROM beverage_rule) || ' rules'")
attack_checks "8a. Injection as the product: the default rule" "Albany|default" /tax product --data-urlencode "jurisdiction=Albany"
attack_checks "8b. Injection as the jurisdiction: 404"         "404"            /tax jurisdiction --data-urlencode "product=milk"
attack_checks "8c. Injection as a jurisdiction name: 404"      "404"            /jurisdictions name
if [ "$DROPPED" -gt 0 ]; then
    echo "      ($DROPPED of $((3 * ${#ATTACKS[@]})) attack requests got no response at all: the network between"
    echo "       here and the API dropped them, so they were skipped. Run from the VM itself to test them.)"
fi
if ! api /beverages > /dev/null; then
    echo "FAIL  The API stopped answering after the injection tries"
    FAILED=$((FAILED + 1))
fi
check "8d. The tables are untouched afterwards ($ROWS_BEFORE)" \
    "$ROWS_BEFORE" \
    "$(sql "SELECT (SELECT count(*) FROM jurisdiction) || ' jurisdictions, '
                || (SELECT count(*) FROM beverage_rule) || ' rules'")"

# Step 25.2: time each request the class way, with curl -w "%{time_total}"
# (seconds). Each request opens its own connection to the database, runs the
# query, and closes it. This only reports; being slow doesn't fail the check.
SLOWEST=0
time_request() {   # time_request "label" path [query parameters...]
    local label=$1 path=$2
    shift 2
    local ms
    ms=$(curl -s -f -G -o /dev/null -w "%{time_total}" "$API$path" "$@" < /dev/null \
        | awk '{printf "%d", $1 * 1000 + 0.5}')
    printf "  %4s ms  %s\n" "$ms" "$label"
    if [ "$ms" -gt "$SLOWEST" ]; then
        SLOWEST=$ms
    fi
}
echo
echo "Timing each request (the bonus is under 500 ms):"
time_request "lemonade in Yonkers"         /tax --data-urlencode "product=lemonade"    --data-urlencode "jurisdiction=Yonkers"
time_request "milk in St. Lawrence"        /tax --data-urlencode "product=milk"        --data-urlencode "jurisdiction=St. Lawrence"
time_request "cola in Brooklyn"            /tax --data-urlencode "product=cola"        --data-urlencode "jurisdiction=Brooklyn"
time_request "lemonade in Saint Lawrence"  /tax --data-urlencode "product=lemonade"    --data-urlencode "jurisdiction=Saint Lawrence"
time_request "juice in Albany"             /tax --data-urlencode "product=juice"       --data-urlencode "jurisdiction=Albany"
time_request "Miller Lite in Albany"       /tax --data-urlencode "product=Miller Lite" --data-urlencode "jurisdiction=Albany"
time_request "lemonade in Oneida"          /tax --data-urlencode "product=lemonade"    --data-urlencode "jurisdiction=Oneida"
time_request "jurisdictions named lawrence" /jurisdictions --data-urlencode "name=lawrence"
time_request "every beverage rule"         /beverages
if [ "$SLOWEST" -lt 500 ]; then
    echo "Slowest request: $SLOWEST ms, under the 500 ms bonus target."
else
    echo "Slowest request: $SLOWEST ms, OVER the 500 ms bonus target."
fi

echo
if [ "$FAILED" -eq 0 ]; then
    echo "All checks passed: the API gives the same answers as psql."
else
    echo "$FAILED check(s) FAILED: the API and psql disagree." >&2
    exit 1
fi
