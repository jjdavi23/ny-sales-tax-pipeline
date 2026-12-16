# Use model

We wrote this before designing the JSON and the tables, so we knew what they had to support.

A shopper or store clerk types two things:

1. **A drink**, like "lemonade", "beer" or "milk"
2. **A place**: a county, a city or a New York City borough

They get back the tax rate and the parts it's made of, whether the drink is taxable or exempt,
any conditions, and the state's own sentence that says so.

We assume a normal sale at a food store to someone who will drink it somewhere else, which is
what the bulletin covers.

## Examples

| Drink | Place | Answer | Why |
|---|---|---|---|
| lemonade | Yonkers | 8.875% | 4 state + 4.5 local + 0.375 MCTD |
| milk | St. Lawrence | 0%, exempt | Dairy is exempt |
| cola | Brooklyn | 8.875% | Brooklyn is another name for New York City |
| lemonade | Saint Lawrence | 8% | Another spelling of St. Lawrence |
| juice | Albany | 3 answers | It depends on how much is real juice and if it's carbonated |
| Miller Lite | Albany | 8% by default | Not listed, so we use the general rule |
| lemonade | Oneida | 2 answers | Oneida is both a county and a city |

## Must have

- M1. Return the combined rate and its state, local and MCTD parts.
- M2. Return 0% for exempt drinks, with the sentence that makes them exempt.
- M3. Match names without caring about capitals, and accept part of a name, a borough or another
  spelling.
- M4. If a name fits more than one place, return all of them with their reporting codes.
- M5. If a drink isn't listed, use the default rule (most beverages are taxable) and say so.
- M6. Store rates as exact decimals.
- M7. Return JSON from a REST endpoint.

## Should have

- S1. List every beverage category so users know what to type.
- S2. Store the rules about who is buying, but don't apply them, since we can't know that.
- S3. Answer in under 500 ms.

## Out of scope

Brand names, ZIP codes, past rates, and food that isn't a beverage. Our two sources don't cover
them.
