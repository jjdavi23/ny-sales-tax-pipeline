"""The API. Each endpoint calls a function in store/lookup.py and returns JSON.

Run from the repo root:
    .venv/bin/uvicorn serve.app:app --reload

"""

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException

# lookup.py is in store/, so tell Python to look there too
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "store"))

from lookup import find_jurisdictions, get_tax, list_beverage_rules  # noqa: E402

app = FastAPI(title="New York sales tax on beverages")


def require_text(name: str, value: str) -> None:
    """Send a 400 if the search is blank."""
    # a blank search would match every place and every rule
    if not value.strip():
        raise HTTPException(status_code=400, detail=f"{name} can't be blank")


@app.get("/tax")
def tax(product: str, jurisdiction: str):
    """The sales tax on a drink in a place."""
    require_text("product", product)
    require_text("jurisdiction", jurisdiction)
    try:
        rows = get_tax(product, jurisdiction)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # keep this outside the try, or the except would turn our 404 into a 500.
    # unknown drinks use the default rule, so no rows means the place wasn't found
    if not rows:
        raise HTTPException(status_code=404, detail=f"no jurisdiction matches '{jurisdiction}'")
    return {
        "status": "success",
        "count": len(rows),
        "filters": {"product": product, "jurisdiction": jurisdiction},  # what they searched for
        "data": rows,
    }


@app.get("/jurisdictions")
def jurisdictions(name: str):
    """Every place that matches a name, with the parts of its rate."""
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
    """Every drink rule and the words that find it."""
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
