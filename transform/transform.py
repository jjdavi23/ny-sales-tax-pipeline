"""Turn the two CSVs into data/processed/ny_sales_tax.json.

Run from the repo root:
    .venv/bin/python transform/transform.py

If something doesn't look right the script stops instead of guessing, because
a wrong tax rate is worse than no answer. docs/schema.md explains our choices.
"""

import json
import pathlib
from decimal import Decimal

import pandas as pd

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB718_CSV = REPO_ROOT / "data" / "extracted" / "pub718_rates.csv"
BEVERAGES_CSV = REPO_ROOT / "data" / "extracted" / "beverages.csv"
OUT_JSON = REPO_ROOT / "data" / "processed" / "ny_sales_tax.json"

# where the data came from. The sha256 values are from data/raw/MANIFEST.md

SOURCES = [
    {
        "source_id": "pub718",
        "title": "Publication 718, New York State Sales and Use Tax Rates by Jurisdiction",
        "publisher": "New York State Department of Taxation and Finance",
        "url": "https://www.tax.ny.gov/pdf/publications/sales/pub718.pdf",
        "format": "PDF",
        "edition": "Publication 718 (2/25)",
        "effective_date": "2025-03-01",
        "downloaded_on": "2026-12-03",
        "sha256": "697364430b70f44db8d6a5b89b743afa97d0ebb2daa0d53a728b8c253aa7d127",
        "scope_note": None,
    },
    {
        "source_id": "tb-st-65",
        "title": "Tax Bulletin ST-65, Beverages Sold by Food Stores",
        "publisher": "New York State Department of Taxation and Finance",
        "url": "https://www.tax.ny.gov/pubs_and_bulls/tg_bulletins/st/beverages_sold_by_food_stores.htm",
        "format": "HTML",
        "edition": "TB-ST-65, updated October 16, 2026",
        "effective_date": None,
        "downloaded_on": "2026-12-03",
        "sha256": "719485c05e7e3205ed973258c2716f0e3fd6b25937f07f97c8f4946103bc5478",
        "scope_note": None,  # main() fills this in
    },
]

# the PDF prints rates like 8⅜, so this is what each fraction is worth

FRACTIONS = {
    "": Decimal("0"),
    "⅛": Decimal("0.125"),
    "¼": Decimal("0.25"),
    "⅜": Decimal("0.375"),
    "½": Decimal("0.5"),
    "⅝": Decimal("0.625"),
    "¾": Decimal("0.75"),
    "⅞": Decimal("0.875"),
}

# the tiered part: printed rate = 4% state + local + 3/8% MCTD (only if it has a *)
STATE_RATE = Decimal("4")
MCTD_RATE = Decimal("0.375")
STATE_ONLY_NAME = "New York State only"

RATE_LAYERS = [
    {
        "layer": "state",
        "rate": STATE_RATE,
        "applies_to": "Every jurisdiction in New York State",
        "source_id": "pub718",
    },
    {
        "layer": "mctd",
        "rate": MCTD_RATE,
        "applies_to": "Jurisdictions marked * in Publication 718 (the Metropolitan Commuter "
        "Transportation District): \"Rates in these jurisdictions include 3/8% imposed for "
        "the benefit of the Metropolitan Commuter Transportation District.\"",
        "source_id": "pub718",
    },
]

# endings the PDF adds to some names, we use them to tell what kind of row it is
SEE_NYC = " – see New York City"
EXCEPT = " – except"
CITY = " (city)"
NYC_NAME = "New York City"

# other ways people might type a name
SPELLING_VARIANTS = {
    "Saint Lawrence": "St. Lawrence",
    "NYC": NYC_NAME,
}

# what each sentence in the bulletin means, written by hand. The key is the exact
# sentence, so if the state ever rewords one it won't be found and the script stops

BEVERAGE_RULES = {
    "fruit drinks, whether or not carbonated, that contain less than 70% natural fruit juice (for example, lemonade and cranberry juice cocktail);": {
        "category": "Fruit drinks with less than 70% fruit juice",
        "conditions": "Less than 70% natural fruit juice, carbonated or not",
        "search_terms": ["fruit drink", "juice", "juice drink", "lemonade", "cranberry juice cocktail"],
    },
    "alcoholic beverages (for example, beer, cocktails, hard cider, hard lemonade, liquor, liqueur, mixed drinks, spirits, and wine);": {
        "category": "Alcoholic beverages",
        "conditions": None,
        "search_terms": ["alcoholic beverage", "beer", "cocktail", "hard cider", "hard lemonade",
                         "liquor", "liqueur", "mixed drink", "spirits", "wine"],
    },
    "nonalcoholic beer, spirits, and wine (containing less than 0.5% alcohol, but not alcohol free);": {
        "category": "Nonalcoholic beer, spirits, and wine",
        "conditions": "Less than 0.5% alcohol, but not alcohol-free",
        "search_terms": ["nonalcoholic beer", "non-alcoholic beer", "nonalcoholic wine",
                         "non-alcoholic wine", "nonalcoholic spirits", "beer", "wine"],
    },
    "bottled water, including flavored and vitamin waters;": {
        "category": "Bottled water",
        "conditions": "Includes flavored and vitamin waters",
        "search_terms": ["bottled water", "water", "flavored water", "vitamin water"],
    },
    "carbonated drinks, including carbonated 70%-100% natural fruit juice (for example, sparkling apple cider, colas, flavored sodas, root beer, ginger ale, and alcohol free beer);": {
        "category": "Carbonated drinks",
        "conditions": "Carbonated, including carbonated 70%-100% natural fruit juice",
        "search_terms": ["carbonated drink", "soda", "cola", "flavored soda", "root beer",
                         "ginger ale", "sparkling apple cider", "alcohol free beer",
                         "alcohol-free beer", "juice"],
    },
    "flavored drinks (for example, chocolate and strawberry Yoo-hoo®, and vanilla drinks), but not including drinks that qualify as dietary or health supplements;": {
        "category": "Flavored drinks",
        "conditions": "Not a drink that qualifies as a dietary or health supplement",
        "search_terms": ["flavored drink", "chocolate drink", "strawberry drink", "vanilla drink", "yoo-hoo"],
    },
    "cocktail mixes and other drink mixes;": {
        "category": "Cocktail and drink mixes",
        "conditions": None,
        "search_terms": ["cocktail mix", "drink mix"],
    },
    "energy and sport drinks;": {
        "category": "Energy and sport drinks",
        "conditions": None,
        "search_terms": ["energy drink", "sport drink", "sports drink"],
    },
    "hot and cold coffee or tea sold and served in a cup or other container, with or without a lid;": {
        "category": "Coffee or tea served in a cup",
        "conditions": "Hot or cold, sold and served in a cup or other container, with or without a lid",
        "search_terms": ["coffee", "tea", "iced coffee", "iced tea", "hot coffee", "hot tea"],
    },
    "beverages that are intended to be consumed on the premises where they are sold (for example, at a snack bar area in a food store); and": {
        "category": "Beverages consumed on the premises",
        "conditions": "Intended to be consumed where sold (for example, at a food store's snack bar)",
        "search_terms": [],  # about where you drink it, so there's nothing to search
    },
    "hot chocolate.": {
        "category": "Hot chocolate",
        "conditions": None,
        "search_terms": ["hot chocolate"],
    },
    "dairy products (for example, milk, chocolate milk, yogurt drinks, etc.);": {
        "category": "Dairy products",
        "conditions": None,
        "search_terms": ["dairy", "milk", "chocolate milk", "yogurt drink"],
    },
    "70%-100% non-carbonated natural fruit juice (including boxes, cartons, jugs, bottles, or frozen concentrate);": {
        "category": "Fruit juice, 70%-100%, not carbonated",
        "conditions": "70%-100% natural fruit juice, not carbonated",
        "search_terms": ["fruit juice", "juice", "frozen juice concentrate"],
    },
    "vegetable juice (including cans, bottles, or cartons);": {
        "category": "Vegetable juice",
        "conditions": None,
        "search_terms": ["vegetable juice"],
    },
    "unheated coffee products (caffeinated, decaffeinated, beans, grounds, instant, flavored, and specialty coffees sold in bottles or cans);": {
        "category": "Unheated coffee products",
        "conditions": "Not heated: beans, grounds, instant, or coffee sold in bottles or cans",
        "search_terms": ["coffee", "coffee beans", "ground coffee", "instant coffee",
                         "decaf coffee", "bottled coffee", "canned coffee"],
    },
    "unheated tea and tea products (caffeinated, decaffeinated, bagged, powdered, concentrated liquid mixes sold in canisters or envelopes, flavored, herbal, iced, instant, loose, or leaves, and specialty teas sold in bottles or cans);": {
        "category": "Unheated tea and tea products",
        "conditions": "Not heated: bags, powder, mixes, loose leaves, or tea sold in bottles or cans",
        "search_terms": ["tea", "tea bags", "herbal tea", "iced tea", "instant tea",
                         "loose tea", "bottled tea"],
    },
    "liquid or dry nondairy coffee creamers sold in bottles, canisters, or packets;": {
        "category": "Nondairy coffee creamers",
        "conditions": None,
        "search_terms": ["coffee creamer", "creamer", "nondairy creamer"],
    },
    "chocolate/cocoa powders sold in boxes, envelopes, or jars, and syrups sold in squeeze bottles or cans;": {
        "category": "Chocolate and cocoa powders and syrups",
        "conditions": "Powders in boxes, envelopes, or jars; syrups in squeeze bottles or cans",
        "search_terms": ["cocoa powder", "chocolate powder", "chocolate syrup", "cocoa"],
    },
    "alcohol-free wine (zero percent alcohol);": {
        "category": "Alcohol-free wine",
        "conditions": "Zero percent alcohol",
        "search_terms": ["alcohol-free wine", "alcohol free wine", "wine"],
    },
    "baby formula; and": {
        "category": "Baby formula",
        "conditions": None,
        "search_terms": ["baby formula", "infant formula"],
    },
    "soy milk sold in cans, bottles, or cartons.": {
        "category": "Soy milk",
        "conditions": None,
        "search_terms": ["soy milk"],
    },
}

# the paragraphs in the bulletin, we find these two by how they start
DEFAULT_RULE_START = "Most beverages sold by food stores"
DEFINITION_START = "Beverages are liquids that are suitable for humans to drink."
# these depend on who is buying, so we store them but never apply them
PURCHASE_RULES = {
    "Bottle deposits are not subject to sales tax.": {
        "topic": "Bottle deposits",
        "certificate_form": None,
        "effect": "Never taxed",
    },
    "Sales of beverages are not taxable if the purchaser is an exempt organization that gives the seller a properly completed Form ST-119.1, Exempt Organization Exempt Purchase Certificate.": {
        "topic": "Exempt purchasers",
        "certificate_form": "ST-119.1",
        "effect": "Not taxed when an exempt organization gives the seller Form ST-119.1",
    },
    "Taxable beverages may be purchased for resale without payment of tax provided the purchaser gives the seller a properly completed Form ST-120, Resale Certificate. The purchaser will collect tax when the beverage is resold at retail. If a purchaser does pay sales tax on a purchase, it may later take a credit on its sales tax return. See Tax Bulletin Sales Tax Credits (TB-ST-810).": {
        "topic": "Purchases for resale",
        "certificate_form": "ST-120",
        "effect": "Not taxed when the buyer gives Form ST-120 and will resell the beverage; tax is collected on the resale",
    },
    "An exempt beverage may be purchased without payment of tax even if the purchaser will later resell it in a taxable manner. For example, a restaurant may purchase exempt beverages without tax at a food store and resell the beverages as part of a taxable meal, without giving the seller a resale or other exemption certificate. However, the restaurant must collect tax when it sells the beverage at the restaurant.": {
        "topic": "Purchases for resale",
        "certificate_form": None,
        "effect": "An exempt beverage stays untaxed when bought, even if it is later resold in a taxable way (e.g. in a restaurant meal)",
    },
}


def parse_rate(printed: str) -> Decimal:
    """Turn '8⅜' into 8.375."""
    printed = printed.strip()
    # split it into the whole number and the fraction
    whole = printed.rstrip("".join(FRACTIONS))
    fraction = printed[len(whole):]
    if not whole.isdigit() or fraction not in FRACTIONS:
        raise ValueError(f"Can't read the rate {printed!r}")
    return Decimal(whole) + FRACTIONS[fraction]


def to_number(value: Decimal) -> int | float:
    """Turn a Decimal into a normal number, since JSON doesn't have Decimals."""
    if value == value.to_integral_value():
        return int(value)
    as_float = float(value)
    # make sure the float didn't round anything
    if Decimal(as_float) != value:
        raise ValueError(f"{value} can't be written exactly as a JSON number")
    return as_float


def build_jurisdictions(pub718: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    """Turn the rate rows into places, plus a list of their other names."""
    jurisdictions: list[dict] = []
    aliases: list[dict] = []
    current_county: str | None = None   # the county the next cities belong to
    used_rows = 0

    for row in pub718.itertuples(index=False):
        printed_name = row.jurisdiction
        # "Brooklyn – see New York City" is just another name for NYC
        if printed_name.endswith(SEE_NYC):
            if row.rate or row.reporting_code:
                raise ValueError(f"Alias row {printed_name!r} has its own rate or code")
            aliases.append({"alias": printed_name[: -len(SEE_NYC)], "target_name": NYC_NAME,
                            "origin": "Publication 718"})
            used_rows += 1
            continue

        code = row.reporting_code
        if not (len(code) == 4 and code.isdigit()):
            raise ValueError(f"Bad reporting code {code!r} for {printed_name!r}")
        combined = parse_rate(row.rate)
        in_mctd = row.footnote_marker == "*"

        # work out if this row is the state, NYC, another city or a county
        if printed_name == STATE_ONLY_NAME:
            kind, name, county_code = "state", printed_name, None
            if in_mctd or combined != STATE_RATE:
                raise ValueError("The state-only row should be exactly 4% with no MCTD")
            current_county = None
        elif printed_name == NYC_NAME:
            # NYC covers five counties, so it doesn't belong to one
            kind, name, county_code = "city", NYC_NAME, None
            current_county = None
        elif printed_name.endswith(CITY):
            if current_county is None:
                raise ValueError(f"City {printed_name!r} doesn't follow a '– except' county")
            kind, name, county_code = "city", printed_name[: -len(CITY)], current_county
        else:
            kind, county_code = "county", None
            if printed_name.endswith(EXCEPT):
                # the cities in this county are the next rows, so remember its code
                name = printed_name[: -len(EXCEPT)]
                current_county = code
            else:
                name = printed_name
                current_county = None

        # the PDF only gives the total, so subtract the other parts to get the local rate
        local = combined - STATE_RATE - (MCTD_RATE if in_mctd else 0)
        if not Decimal("0") <= local <= Decimal("5"):
            raise ValueError(f"Local rate {local} for {printed_name!r} is out of range")
        if STATE_RATE + local + (MCTD_RATE if in_mctd else 0) != combined:
            raise ValueError(f"Parts don't add up for {printed_name!r}")

        jurisdictions.append({
            "reporting_code": code,
            "name": name,
            "name_as_printed": printed_name,
            "kind": kind,
            "county_code": county_code,
            "has_city_exceptions": printed_name.endswith(EXCEPT),
            "rate": {
                "as_printed": row.rate,
                "combined": to_number(combined),
                "state": to_number(STATE_RATE),
                "local": to_number(local),
                "mctd": to_number(MCTD_RATE if in_mctd else Decimal("0")),
            },
            "in_mctd": in_mctd,
            "source_id": "pub718",
        })
        used_rows += 1

    # make sure we didn't skip any rows
    if used_rows != len(pub718):
        raise ValueError(f"Used {used_rows} of {len(pub718)} Publication 718 rows")

    # a county that says "except" should have at least one city after it
    for j in jurisdictions:
        if j["has_city_exceptions"] and not any(c["county_code"] == j["reporting_code"] for c in jurisdictions):
            raise ValueError(f"{j['name_as_printed']!r} has no cities after it")

    # a city is in the MCTD if its county is, so the two should always agree.
    # this is why the database only stores it once per county
    by_code = {j["reporting_code"]: j for j in jurisdictions}
    for j in jurisdictions:
        if j["county_code"] and j["in_mctd"] != by_code[j["county_code"]]["in_mctd"]:
            raise ValueError(f"{j['name_as_printed']!r} and its county disagree about the MCTD")

    # names can repeat (Oneida is a county and a city) but codes can't
    codes = [j["reporting_code"] for j in jurisdictions]
    if len(codes) != len(set(codes)):
        raise ValueError("A reporting code appears twice")

    # point each alias at the code of the place it means
    by_name: dict[str, list[str]] = {}
    for j in jurisdictions:
        by_name.setdefault(j["name"], []).append(j["reporting_code"])
    for alias_name, target in SPELLING_VARIANTS.items():
        aliases.append({"alias": alias_name, "target_name": target, "origin": "spelling variant"})
    for a in aliases:
        matches = by_name.get(a.pop("target_name"), [])
        if len(matches) != 1:
            raise ValueError(f"Alias {a['alias']!r} doesn't point at exactly one jurisdiction")
        a["reporting_code"] = matches[0]
    alias_names = [a["alias"].lower() for a in aliases]
    if len(alias_names) != len(set(alias_names)):
        raise ValueError("An alias appears twice")
    return jurisdictions, aliases


def build_rules(beverages: pd.DataFrame) -> tuple[list[dict], dict, list[dict], str]:
    """Turn the bulletin's sentences into drink rules and purchase rules."""
    beverage_rules: list[dict] = []
    purchase_rules: list[dict] = []
    default_rule = None
    definition = None
    used_rows = 0

    for row in beverages.itertuples(index=False):
        sentence = row.original_sentence
        # rows from the two product lists already say taxable or nontaxable
        if row.taxable_or_exempt in ("Taxable", "Nontaxable"):
            if sentence not in BEVERAGE_RULES:
                raise ValueError(f"No interpretation written for: {sentence!r}")
            rule = BEVERAGE_RULES[sentence]
            beverage_rules.append({
                "rule_id": len(beverage_rules) + 1,
                "category": rule["category"],
                "taxable": row.taxable_or_exempt == "Taxable",
                "conditions": rule["conditions"],
                "search_terms": rule["search_terms"],
                "source_sentence": sentence,
                "source_id": "tb-st-65",
            })
        # "most beverages are taxed", which we use for any drink that isn't listed
        elif sentence.startswith(DEFAULT_RULE_START):
            default_rule = {
                "rule_id": 0,
                "category": "Beverages not listed in the bulletin",
                "taxable": True,
                "conditions": "Applies only when no listed rule matches the product",
                "source_sentence": sentence,
                "source_id": "tb-st-65",
            }
        elif sentence.startswith(DEFINITION_START):
            definition = sentence
        elif sentence in PURCHASE_RULES:
            purchase_rules.append({"rule_id": len(purchase_rules) + 1, **PURCHASE_RULES[sentence],
                                   "source_sentence": sentence, "source_id": "tb-st-65"})
        else:
            raise ValueError(f"No interpretation written for: {sentence!r}")
        used_rows += 1

    # same idea as before: use every row, and every rule we wrote
    if used_rows != len(beverages):
        raise ValueError(f"Used {used_rows} of {len(beverages)} beverage rows")
    if default_rule is None or definition is None:
        raise ValueError("The default rule or the definition of a beverage is missing")
    if len(beverage_rules) != len(BEVERAGE_RULES) or len(purchase_rules) != len(PURCHASE_RULES):
        raise ValueError("Some interpretations in the script were never used")
    categories = [r["category"] for r in beverage_rules]
    if len(categories) != len(set(categories)):
        raise ValueError("A beverage category appears twice")
    for r in beverage_rules:
        if len(r["search_terms"]) != len(set(r["search_terms"])):
            raise ValueError(f"A search term repeats in {r['category']!r}")
    return beverage_rules, default_rule, purchase_rules, definition


def main() -> None:
    # dtype=str keeps the leading zeros in codes like 0021
    pub718 = pd.read_csv(PUB718_CSV, dtype=str, keep_default_na=False, encoding="utf-8")
    beverages = pd.read_csv(BEVERAGES_CSV, dtype=str, keep_default_na=False, encoding="utf-8")

    jurisdictions, aliases = build_jurisdictions(pub718)
    beverage_rules, default_rule, purchase_rules, definition = build_rules(beverages)
    SOURCES[1]["scope_note"] = definition

    data = {
        "sources": SOURCES,
        "rate_layers": [{**layer, "rate": to_number(layer["rate"])} for layer in RATE_LAYERS],
        "jurisdictions": jurisdictions,
        "aliases": aliases,
        "beverage_rules": beverage_rules,
        "default_rule": default_rule,
        "purchase_rules": purchase_rules,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        # ensure_ascii=False keeps 8⅞ readable in the file
        json.dump(data, f, indent=4, ensure_ascii=False)
        f.write("\n")

    kinds = pd.Series([j["kind"] for j in jurisdictions]).value_counts()
    print(f"Read {len(pub718)} Publication 718 rows and {len(beverages)} beverage rows")
    print(f"Wrote {OUT_JSON.relative_to(REPO_ROOT)}:")
    print(f"  {len(jurisdictions)} jurisdictions ({kinds.get('state', 0)} state, "
          f"{kinds.get('county', 0)} counties, {kinds.get('city', 0)} cities), "
          f"{sum(j['in_mctd'] for j in jurisdictions)} in the MCTD")
    print(f"  {len(aliases)} aliases ({sum(a['origin'] == 'Publication 718' for a in aliases)} "
          f"from Publication 718, {sum(a['origin'] == 'spelling variant' for a in aliases)} spelling variants)")
    print(f"  {len(beverage_rules)} beverage rules ({sum(r['taxable'] for r in beverage_rules)} taxable), "
          f"{sum(len(r['search_terms']) for r in beverage_rules)} search terms, 1 default rule")
    print(f"  {len(purchase_rules)} purchase rules")
    print("Decisions applied: fractions -> decimals; combined = state 4 + local + MCTD 0.375 (*);")
    print("  '– except' counties keep their cities as children; '– see New York City' rows -> aliases;")
    print("  beverage sentences interpreted by hand (see docs/schema.md)")


if __name__ == "__main__":
    main()
