# Use model and requirements (Step 15.1)

Who uses the lookup, what they type, and what they get back. We wrote this before
designing the JSON or the tables (Nov 9: requirements first, then the design), so the
schema in `docs/schema.md` has to support everything listed under **Must** below.

## The use model

A shopper or store clerk types two things (Dec 2 lecture):

1. **A product**, using words close to the state's own terms: "lemonade", "beer",
   "milk", "bottled water", "hot chocolate". The beverages bulletin lists categories and
   examples, not brands.
2. **A jurisdiction**: a county, a city, or a New York City borough, e.g. "Yonkers",
   "St. Lawrence", "Brooklyn".

They get back:

- **The jurisdiction we matched:** its name as printed in Publication 718 and its
  reporting code.
- **The combined sales tax rate**, plus its parts: 4% New York State, the local rate,
  and the ⅜% Metropolitan Commuter Transportation District (MCTD) surcharge where it
  applies. The rate is also shown exactly as printed (e.g. `8⅞`).
- **The beverage rule we matched:** taxable or exempt, its conditions (e.g. "less than
  70% natural fruit juice"), and the exact sentence from the bulletin.
- **The tax rate on this product:** the combined rate if the product is taxable, or
  **0% and "exempt"** if it isn't.
- **Where the answer came from:** Publication 718 (2/25, effective March 1, 2025) and
  Tax Bulletin ST-65, with whether a listed rule or the default rule decided it.

**Assumed sale:** an ordinary retail sale by a food store, for drinking off the
premises. That is the bulletin's own scope ("when sold for human consumption off the
premises"). Beverages consumed on the premises are always taxable.

## Worked examples

These are the answers the finished lookup has to give. Step 21 and Step 25 check them.

| Product | Jurisdiction | What happens | Answer |
|---|---|---|---|
| lemonade | Yonkers | Fruit drink with less than 70% juice → taxable. Yonkers (6511) is 4 state + 4½ local + ⅜ MCTD | **8.875%**, taxable |
| milk | St. Lawrence | Dairy product → exempt | **0%**, exempt (county rate 8% shown for reference) |
| cola | Brooklyn | "Brooklyn" is an alias for New York City (8081); carbonated drink → taxable | **8.875%**, taxable |
| lemonade | Saint Lawrence | "Saint" is a spelling variant of "St."; St. Lawrence – except (4091) | **8%**, taxable |
| juice | Albany | "juice" matches more than one rule (under 70% juice is taxable, 70–100% non-carbonated is exempt, carbonated is taxable) | Every matching rule, each with its own rate and condition |
| Miller Lite | Albany | Brand names aren't in the bulletin → no rule matches | **8%**, taxable **by default** ("most beverages … are subject to sales tax"), labeled as the default |
| lemonade | Oneida | "Oneida" is both a county (3010, 8¾%) and a city in Madison County (2541, 8%) | Both matches, each with its reporting code, so the user can pick |

## Matching rules

**Jurisdictions**

- Case-insensitive, and partial matches count ("lawrence" finds St. Lawrence).
- The 8 "see New York City" rows in Publication 718 become aliases (Bronx, Brooklyn,
  Kings, Manhattan, New York, Queens, Richmond, Staten Island → New York City).
- We add our own spelling-variant aliases, starting with "Saint Lawrence" → St. Lawrence.
- A name that matches more than one place returns **every** match with its reporting
  code. We never pick one silently. Known cases: Oneida (county and city), Oswego
  (county and city), and "New York" (state only, the county alias, and the city).
- A county printed with "– except" (e.g. Westchester) gives the county rate, which
  applies everywhere in the county outside its listed cities. Each of those cities has
  its own row.

**Products**

- Case-insensitive, and partial matches count, against search terms taken from the
  bulletin's categories and its examples (lemonade, cranberry juice cocktail, beer,
  wine, cola, root beer, ginger ale, bottled water, milk, soy milk, baby formula, coffee,
  tea, hot chocolate, …).
- If a term matches several rules, return them all, each with its condition ("return
  the category rule plus its exceptions", Dec 2).
- If nothing matches, apply the bulletin's default (most beverages sold by food stores
  are taxable) and say so.

## Requirements

**Must**

- M1. Look up a product in a jurisdiction and return the combined rate and its state,
  local, and MCTD parts.
- M2. Return 0% and say "exempt" for exempt products, with the bulletin sentence that
  makes them exempt.
- M3. Match jurisdiction names case-insensitively and partially, including NYC boroughs
  and our spelling variants.
- M4. Return every match, with its reporting code, when a name is ambiguous.
- M5. When a product isn't listed, use the default rule and label it as the default.
- M6. Cite the source edition of every answer.
- M7. Store and return rates as exact decimals (8.375), never floating point.
- M8. Return everything as JSON from a REST endpoint.

**Should**

- S1. List every beverage category, so users can see what to type (Dec 2).
- S2. Show the purchaser-based rules as notes: exempt organizations (Form ST-119.1),
  purchases for resale (Form ST-120), and bottle deposits, which are never taxed.
  The lookup doesn't apply them automatically, since it can't know who is buying.
- S3. Answer in under 500 ms (the bonus).
- S4. Look up a jurisdiction by its reporting code.

**Out of scope**

- **Brand names** ("Miller Lite" → beer). That needs an AI or MCP connector, which the
  professor said is optional and not covered (Dec 2).
- **ZIP codes and street addresses.** Publication 718 itself says reporting codes, not
  ZIP codes, identify a location, and points to the state's online lookup service for
  addresses.
- **Food that isn't a beverage.** Our sources only cover beverages sold by food stores.
- **Past rates.** Publication 718 lists only the current rates; past rates are in
  Publication 718-A, which we didn't use.
