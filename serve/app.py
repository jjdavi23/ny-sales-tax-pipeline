"""Stage 5: the REST API (Step 24), in the style of class supplier_queries.py.

Each endpoint answers one question by calling a store/lookup.py function, and
returns the class response shape:

    {"status": "success", "count": <rows>, "filters": {<what was searched>}, "data": [<rows>]}

REST puts the search criteria in the URL, so they're query parameters (Nov 30):

    GET /tax?product=lemonade&jurisdiction=Yonkers
    GET /jurisdictions?name=lawrence
    GET /beverages

Run it from the repo root (needs your own .env, and campus or the VPN for hopper01):

    .venv/bin/uvicorn serve.app:app --reload        (macOS / Linux)
    .venv/Scripts/uvicorn serve.app:app --reload    (Windows)

then open http://127.0.0.1:8000/tax?product=lemonade&jurisdiction=Yonkers in a
browser. The raw JSON is our "minimal rendering" (professor, Nov 30), and
http://127.0.0.1:8000/docs lists every endpoint with a "Try it out" button.

Status codes (books guide Part 11):
    200  it worked
    400  a search box was left blank
    404  no jurisdiction matched the name
    422  a required parameter is missing (FastAPI sends this by itself)
    500  anything else went wrong, e.g. the database can't be reached
"""

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException

# lookup.py does `from connect import connect`, which only works when store/ is on
# Python's import path. uvicorn starts in the repo root, so add store/ first.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "store"))

from lookup import find_jurisdictions, get_tax, list_beverage_rules  # noqa: E402

app = FastAPI(title="New York sales tax on beverages")


def require_text(name: str, value: str) -> None:
    """Reject a blank search. lookup.py matches partially, so an empty string
    would match every jurisdiction and every rule (77 x 22 rows)."""
    if not value.strip():
        raise HTTPException(status_code=400, detail=f"{name} can't be blank")


@app.get("/tax")
def tax(product: str, jurisdiction: str):
    """The sales tax on a product in a jurisdiction: one row per matching
    (jurisdiction, rule) pair, with the rate's layers and the bulletin sentence."""
    require_text("product", product)
    require_text("jurisdiction", jurisdiction)
    try:
        rows = get_tax(product, jurisdiction)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # Outside the try, so the 404 isn't caught by the except and turned into a 500.
    # get_tax always returns a rule (the default rule if nothing else matches), so
    # an empty list can only mean no jurisdiction matched.
    if not rows:
        raise HTTPException(status_code=404, detail=f"no jurisdiction matches '{jurisdiction}'")
    return {
        "status": "success",
        "count": len(rows),
        "filters": {"product": product, "jurisdiction": jurisdiction},
        "data": rows,
    }


@app.get("/jurisdictions")
def jurisdictions(name: str):
    """Every jurisdiction whose name or alias matches, with its rate layers."""
    require_text("name", name)
    try:
        rows = find_jurisdictions(name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if not rows:
        raise HTTPException(status_code=404, detail=f"no jurisdiction matches '{name}'")
    return {
        "status": "success",
        "count": len(rows),
        "filters": {"name": name},
        "data": rows,
    }


@app.get("/beverages")
def beverages():
    """Every beverage category with its search terms, so users can see what to type."""
    try:
        rows = list_beverage_rules()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {
        "status": "success",
        "count": len(rows),
        "filters": {},
        "data": rows,
    }
