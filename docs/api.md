# The API

Stage 5 of the pipeline: a REST API, written with FastAPI, that answers "what's the sales tax
on this beverage in this place?" from the database. The code is in `serve/app.py`; the SQL
it runs is in `store/lookup.py`.

Everything here is a `GET` request with its search terms in the URL, so a browser is
enough to use it: the raw JSON it shows is our "minimal rendering".

## Where it runs

| Where | Base URL | Reads from | Who can reach it |
|---|---|---|---|
| Your laptop | `http://127.0.0.1:8000` | hopper01 (or Cloud SQL, depending on `.env`) | Only you |
| The VM | `http://<external IP>:8000` | Cloud SQL, as the read-only `tax_api` user | SLU's network only |

To start it on your laptop, see the [README's quick start](../README.md#quick-start).
To start it on the VM, see [database.md](database.md#cloud-sql-and-the-vm-steps-2627).
The VM's external IP can change each time it starts, so check it in the console first.

FastAPI also builds an interactive page at **`/docs`**, which lists every endpoint with a
"Try it out" button, and a machine-readable description at `/openapi.json`.

## Every answer has the same shape

The class response shape (books guide, Parts 11–18):

```json
{
  "status": "success",
  "count": 1,
  "filters": {"product": "lemonade", "jurisdiction": "Yonkers"},
  "data": [ ... one object per row ... ]
}
```

- `count` is the number of objects in `data`.
- `filters` repeats what you searched for, exactly as you typed it.
- Rates are percentages: `8.875` means 8.875%.

## How names are matched

The same rules apply to every search box:

1. **Capitals and extra spaces don't matter.** `YONKERS`, `yonkers`, and ` Yonkers ` all work.
2. **An exact match wins.** If a name or alias matches exactly, only exact matches are
   returned. `Albany` returns only Albany county. `Oneida` returns two jurisdictions,
   because a county and a city are both named exactly `Oneida` (Oswego too).
3. **Otherwise, any name containing your text matches.** `lawrence` finds St. Lawrence;
   `new york` finds both New York State and New York City.
4. **Aliases count.** The five NYC boroughs (`Brooklyn`, `Manhattan`, `Queens`, `Bronx`,
   `Staten Island`), their county names as Pub 718 prints them (`Kings (Brooklyn)`, ...),
   `NYC`, and `Saint Lawrence` all lead to the right jurisdiction.
5. **`%` and `_` are ordinary characters.** In SQL `LIKE` they're wildcards, so we escape
   them: searching for `%` doesn't match everything.

## `GET /tax`: the tax on a product in a place

The main endpoint. It answers the question from our use model.

| Parameter | Required | Example | What it is |
|---|---|---|---|
| `product` | yes | `lemonade` | A beverage, in words close to the bulletin's ("milk", "beer", "iced tea") |
| `jurisdiction` | yes | `Yonkers` | A county, a city, an NYC borough, or `New York State` |

**Example:** <http://127.0.0.1:8000/tax?product=lemonade&jurisdiction=Yonkers>

```json
{
  "status": "success",
  "count": 1,
  "filters": {"product": "lemonade", "jurisdiction": "Yonkers"},
  "data": [
    {
      "reporting_code": "6511",
      "jurisdiction": "Yonkers",
      "kind": "city",
      "county_name": "Westchester",
      "state_rate": 4.0,
      "local_rate": 4.5,
      "mctd_rate": 0.375,
      "combined_rate": 8.875,
      "combined_rate_as_printed": "8⅞",
      "category": "Fruit drinks with less than 70% fruit juice",
      "taxable": true,
      "conditions": "Less than 70% natural fruit juice, carbonated or not",
      "matched_by": "exact",
      "tax_rate": 8.875,
      "source_sentence": "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail);"
    }
  ]
}
```

**The answer is `tax_rate`.** Each field:

| Field | Meaning |
|---|---|
| `reporting_code` | The 4-digit code Publication 718 gives the jurisdiction |
| `jurisdiction` | Its name as printed in Publication 718 |
| `kind` | `state`, `county`, or `city` |
| `county_name` | For a city, the county it's in; `null` for a county or the state |
| `state_rate` | The state's 4% |
| `local_rate` | The county's or city's own rate |
| `mctd_rate` | The ⅜% Metropolitan Commuter Transportation District surcharge (12 jurisdictions), otherwise 0 |
| `combined_rate` | `state_rate + local_rate + mctd_rate`: the rate printed in Publication 718 |
| `combined_rate_as_printed` | The same rate, written exactly as Publication 718 prints it, fractions included |
| `category` | The bulletin's beverage category the product matched |
| `taxable` | `true` if that category is taxed, `false` if it's exempt |
| `conditions` | When the rule applies (for example, the juice percentage), or `null` |
| `matched_by` | `exact` (the product is one of the category's search terms), `partial` (a term contains it), or `default` (nothing matched) |
| `tax_rate` | **The tax on this product here**: `combined_rate` if taxable, `0` if exempt |
| `source_sentence` | The bulletin's own sentence, so the answer can be checked against the source |

**More examples** (all from our hopper01 database):

| URL | Result |
|---|---|
| `/tax?product=milk&jurisdiction=St. Lawrence` | `tax_rate` **0**: dairy products are exempt (`taxable: false`) |
| `/tax?product=cola&jurisdiction=Brooklyn` | **8.875**: Brooklyn is an alias of New York City |
| `/tax?product=kombucha&jurisdiction=Albany` | **8**, `matched_by: "default"`: kombucha isn't in the bulletin, so the default rule (most beverages are taxable) applies |
| `/tax?product=juice&jurisdiction=Albany` | **3 rows**: "juice" is a search term of three categories (fruit drinks under 70% juice and carbonated drinks are taxable; 70–100% juice is exempt), so the user can see which one their drink is |
| `/tax?product=lemonade&jurisdiction=Oneida` | **2 rows**: Oneida county (8.75%) and Oneida city (8%) are different jurisdictions with the same name |

**Errors:**

| Status | When | Body |
|---|---|---|
| 400 | A parameter is blank | `{"detail": "jurisdiction can't be blank"}` |
| 404 | No jurisdiction matches | `{"detail": "no jurisdiction matches 'Atlantis'"}` |
| 422 | A parameter is missing (FastAPI sends this by itself) | `{"detail": [{"type": "missing", "loc": ["query", "jurisdiction"], "msg": "Field required", "input": null}]}` |
| 500 | Something else went wrong, e.g. the database can't be reached | `{"detail": "<the database's error message>"}` |

A product never gets a 404: if nothing matches, the default rule answers.

## `GET /jurisdictions`: a place's rate layers

| Parameter | Required | Example | What it is |
|---|---|---|---|
| `name` | yes | `lawrence` | A county, city, borough, or part of a name |

**Example:** <http://127.0.0.1:8000/jurisdictions?name=lawrence>

```json
{
  "status": "success",
  "count": 1,
  "filters": {"name": "lawrence"},
  "data": [
    {
      "reporting_code": "4091",
      "name": "St. Lawrence",
      "kind": "county",
      "county_name": null,
      "in_mctd": false,
      "state_rate": 4.0,
      "local_rate": 4.0,
      "mctd_rate": 0.0,
      "combined_rate": 8.0,
      "combined_rate_as_printed": "8"
    }
  ]
}
```

The fields are the same as `/tax`'s first ten (with `name` instead of `jurisdiction`),
plus `in_mctd`: `true` for the 12 jurisdictions that pay the MCTD surcharge.

`/jurisdictions?name=Brooklyn` returns New York City (8.875%), and
`/jurisdictions?name=new york` returns both New York State (`0021`, the 4% state-only rate)
and New York City.

**Errors:** 400 for a blank name, 404 if nothing matches, 422 if `name` is missing, and 500
as above. The bodies look like `/tax`'s.

## `GET /beverages`: every beverage category

No parameters. It lists the bulletin's 22 categories and the words that find each one, so
a user can see what to type.

**Example:** <http://127.0.0.1:8000/beverages> (the first 2 of 22 rules)

```json
{
  "status": "success",
  "count": 22,
  "filters": {},
  "data": [
    {
      "rule_id": 0,
      "category": "Beverages not listed in the bulletin",
      "taxable": true,
      "conditions": "Applies only when no listed rule matches the product",
      "is_default": true,
      "search_terms": [],
      "source_sentence": "Most beverages sold by food stores, beverage centers, and similar establishments are subject to sales tax. ..."
    },
    {
      "rule_id": 1,
      "category": "Fruit drinks with less than 70% fruit juice",
      "taxable": true,
      "conditions": "Less than 70% natural fruit juice, carbonated or not",
      "is_default": false,
      "search_terms": ["cranberry juice cocktail", "fruit drink", "juice", "juice drink", "lemonade"],
      "source_sentence": "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail);"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `rule_id` | The rule's number; rule 0 is the default rule |
| `category`, `taxable`, `conditions`, `source_sentence` | As in `/tax` |
| `is_default` | `true` only for rule 0, used when no other rule matches |
| `search_terms` | The words that match this rule in `/tax`'s `product` (lowercase) |

**Errors:** only 500, if the database can't be reached.

## Using it from the command line

`curl` works as well as a browser. `--data-urlencode` takes care of spaces and other
special characters in names:

```bash
curl -G http://127.0.0.1:8000/tax --data-urlencode "product=milk" --data-urlencode "jurisdiction=St. Lawrence"
```

## Speed and correctness

`serve/check_api.sh` compares every endpoint's answers with psql's, tries SQL-injection
attacks, and times each request ([database.md](database.md) has the details):

```bash
serve/check_api.sh                              # the API on your laptop
serve/check_api.sh http://<external IP>:8000    # the API on the VM
```

On campus, a lookup takes about 50–140 ms on a laptop reading hopper01, and 406–493 ms on
the VM reading Cloud SQL: both under the 500 ms bonus target.
