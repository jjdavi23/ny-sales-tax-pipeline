# Design decisions

The choices that shaped the project. How we read specific rows and sentences is in
[schema.md](schema.md#how-we-handled-the-tricky-parts).

| # | What we decided | What else we could have done | Why |
|---|---|---|---|
| 1 | Use Python, PostgreSQL, FastAPI and Google Cloud | SQLite, MongoDB, Flask | They're what we learned in class |
| 2 | Show the raw JSON in a browser, with no MCP or GraphQL | Build a web page | The professor said this is enough |
| 3 | Stop with an error when something looks wrong | Guess, or skip the row | A wrong tax rate is worse than no answer |
| 4 | Read the 21 beverage sentences by hand | Use regular expressions or AI | There are few enough to read carefully, and the script stops if the wording changes |
| 5 | Use the reporting code as the primary key | Use the name, or make up an ID | Names repeat (Oneida, Oswego), and the code is the state's own ID |
| 6 | Store each part of a rate, and add them up in a view | Store the combined rate | The total can't disagree with its parts |
| 7 | Store MCTD membership once per county | A flag on every place | A city's membership depends on its county, so a flag would repeat it |
| 8 | Keep a city's county as a foreign key to the same table | A separate county table | A county is also a place with its own code and rate |
| 9 | Return every match | Pick the first one | Picking one could give the wrong rate |
| 10 | Use the default rule for a drink that isn't listed | Say "not found" | The bulletin says most beverages are taxable |
| 11 | Try an exact match before a partial one | Always use partial matches | "lemonade" shouldn't also find "hard lemonade" |
| 12 | Check the JSON with a script that shares no code with the transform | Reuse the transform's code | The same bug can't hide in both |
| 13 | Drop and recreate every table on each rebuild | Update the tables in place | We get the same result every time |
| 14 | Give the API its own read-only login | Use the admin login | Even if someone broke in, they couldn't change the data |
| 15 | Open a new database connection for each request | Keep a pool of connections | It's how we did it in class, and it's still under 500 ms |
