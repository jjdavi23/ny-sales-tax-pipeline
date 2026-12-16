# The database

The tables are described in [schema.md](schema.md).

## Where it is and who can use it

The database is `joe_jacobi_seb_ny` on `hopper01.hpc.stlawu.edu` (PostgreSQL 18), which you can
only reach on campus or through the VPN. There's a copy on Cloud SQL for the API on our VM.

| Who | What they can do |
|---|---|
| `jjdavi23` (owner) | Everything, including rebuilding it |
| `jlaff23`, `sboad24` and `ehar` (professor) | Read every table and the view |
| `tax_api` (Cloud SQL only) | Read every table and the view. The API logs in as this user |

Your login goes in `.env`, which is never committed.

## Rebuilding it

```bash
./rebuild.sh
```

Only the owner can run this. It takes about 5 to 7 seconds, stops at the first error, and does
these steps in order:

1. `extract/run_all.sh` makes the CSVs
2. `transform/transform.py` makes the JSON
3. `transform/check_json.py` checks the JSON against the original documents
4. `store/schema.sql` drops and recreates the tables, and gives everyone read access
5. `store/load.py` loads the JSON
6. `store/verify.sql` checks the result

The load is all or nothing. `load.py` compares every table's row count with the JSON and only
then commits, so an error leaves nothing half loaded.

## Checking it

| Table | Rows |
|---|---|
| `source` | 2 |
| `rate_layer` | 2 |
| `rate_notation` | 11 |
| `jurisdiction` | 77 (1 state, 57 counties, 19 cities) |
| `mctd_member` | 8 |
| `jurisdiction_alias` | 10 |
| `beverage_rule` | 22 |
| `beverage_term` | 88 |
| `purchase_rule` | 4 |

`store/verify.sql` checks these counts, that `8⅞` displays correctly, and that only the right
columns are empty.

## Sample queries

```bash
source .env
psql "$DATABASE_URL" -f store/queries.sql
```

We checked each answer against the PDF or the bulletin:

| Query | Answer |
|---|---|
| 1. Yonkers' rate | 8.875 = 4 + 4.5 + 0.375 |
| 2. Brooklyn, through its alias | New York City, 8.875 |
| 3. Cities with a different rate from their county (a self-join) | Only Yonkers |
| 4. Places in the MCTD | 12 |
| 5. How many places have each rate | 52 at 8%, 6 at 8⅜%, 5 at 7%, 5 at 8¾%, and 9 others |
| 6. Is it taxable? | Lemonade yes, milk no |
| 7. The full lookup | Lemonade in Yonkers 8.875, milk in St. Lawrence 0, Miller Lite in Albany 8 by default |

## Cloud SQL

We copied the database from hopper01 with `pg_dump` and `pg_restore`, then compared a
fingerprint (`md5`) of every table and the view. They're identical.

Cloud SQL gives new users admin-like rights, so we took those away from `tax_api`:

```sql
REVOKE cloudsqlsuperuser FROM tax_api;
ALTER ROLE tax_api NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE joe_jacobi_seb_ny FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE joe_jacobi_seb_ny TO tax_api;
GRANT USAGE ON SCHEMA public TO tax_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO tax_api;
```

## Running the API on the VM

The VM is an `e2-micro` on Google Compute Engine. It has its own copy of the repo and its own
`.env`, with `tax_api`'s login and Cloud SQL's private IP.

1. In the Google Cloud console, start Cloud SQL, then the VM. Copy the VM's external IP, because
   it can change every time.
2. Log in:

   ```bash
   ssh -i ~/.ssh/gcp jjdavi23@<external IP>
   ```

3. Start the API. `nohup` keeps it running after you log out:

   ```bash
   cd ~/ny-sales-tax-pipeline && nohup .venv/bin/uvicorn serve.app:app --host 0.0.0.0 --port 8000 > ~/uvicorn.log 2>&1 &
   ```

4. On campus, open `http://<external IP>:8000/docs`. The first lookup is slow, so do one before
   a demo.
5. Stop the VM and Cloud SQL when you're done, so they don't use up our credits.

## Problems we hit

| Problem | Fix |
|---|---|
| The scripts failed on Windows | They looked for `.venv/bin/python`, but Windows uses `.venv/Scripts/python`. Now they use whichever exists |
| Windows changed the line endings in our `.sh` files, and bash couldn't run them | `.gitattributes` keeps them as LF |
| Running `load.py` twice fails with a duplicate key error | That's expected. Run `rebuild.sh`, which empties the tables first |
| SLU's network blocks URLs that look like SQL injection | `check_api.sh` reports those tests as skipped. We ran them from inside the VM and they passed |
