# The API

The code is in `serve/app.py`, and the SQL it runs is in `store/lookup.py`.

| Where | Address | Who can use it |
|---|---|---|
| Your laptop | `http://127.0.0.1:8000` | Only you. See the [quick start](../README.md#quick-start) |
| The VM | `http://<external IP>:8000` | Anyone on SLU's network. See [how to start it](database.md#running-the-api-on-the-vm) |

Add `/docs` to either address for a page where you can try every endpoint.

Every answer looks like this, and all rates are percentages:

```json
{
  "status": "success",
  "count": 1,
  "filters": {"product": "lemonade", "jurisdiction": "Yonkers"},
  "data": []
}
```

`count` is how many results are in `data`, and `filters` is what you searched for.

**How searching works:** capitals and extra spaces don't matter. An exact match wins, and if
there isn't one, any name containing your text counts. Boroughs, "NYC" and "Saint Lawrence" work
too.

## `GET /tax`

The tax on a drink in a place. Both parameters are required.

| Parameter | Example |
|---|---|
| `product` | `lemonade` |
| `jurisdiction` | `Yonkers` (a county, city or borough) |

<http://127.0.0.1:8000/tax?product=lemonade&jurisdiction=Yonkers> returns this in `data`:

```json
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
```

| Field | Meaning |
|---|---|
| `tax_rate` | **The answer:** the combined rate, or 0 if the drink is exempt |
| `taxable` | `false` means exempt |
| `reporting_code`, `jurisdiction`, `kind`, `county_name` | The place. `county_name` is only filled in for cities |
| `state_rate`, `local_rate`, `mctd_rate` | The parts of the rate |
| `combined_rate`, `combined_rate_as_printed` | The parts added up, and how Publication 718 prints it |
| `category`, `conditions` | The rule that matched and when it applies |
| `matched_by` | `exact`, `partial`, or `default` if the drink isn't listed |
| `source_sentence` | The bulletin's own words |

You can get more than one result. "juice" matches three rules, and "Oneida" is both a county and
a city.

## `GET /jurisdictions`

A place's rate and its parts. `name` is required.

<http://127.0.0.1:8000/jurisdictions?name=lawrence> returns this in `data`:

```json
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
```

## `GET /beverages`

All 22 beverage rules and the words that find them, so you know what to type. It has no
parameters.

<http://127.0.0.1:8000/beverages> returns objects like this in `data`:

```json
{
  "rule_id": 1,
  "category": "Fruit drinks with less than 70% fruit juice",
  "taxable": true,
  "conditions": "Less than 70% natural fruit juice, carbonated or not",
  "is_default": false,
  "search_terms": ["cranberry juice cocktail", "fruit drink", "juice", "juice drink", "lemonade"],
  "source_sentence": "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail);"
}
```

## Errors

| Code | When | Message |
|---|---|---|
| 400 | A search is blank | `product can't be blank` |
| 404 | No place matches | `no jurisdiction matches 'Atlantis'` |
| 422 | A parameter is missing | `Field required` |
| 500 | Something broke on our side, like the database being off | The database's error |

A drink we don't have isn't an error. It gets the default rule.

## Testing it

```bash
serve/check_api.sh                              # on your laptop
serve/check_api.sh http://<external IP>:8000    # on the VM
```

This compares the API's answers with the database, tries SQL injection on every input, and times
each request. Lookups take about 50 to 140 ms on a laptop and 406 to 493 ms on the VM.
