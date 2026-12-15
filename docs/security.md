# Security

How we keep the pipeline's secrets secret, its data correct, and its API available,
organized by the **CIA triad** from class (Dec 2–7): **confidentiality**, **integrity**,
and **availability**.

What we protect:

| Asset | Public or secret? |
|---|---|
| The code, the docs, the raw source files, the JSON | **Public.** The repo is public on GitHub, and the sources are New York State publications |
| The database passwords (hopper01, Cloud SQL's `postgres` admin, Cloud SQL's `tax_api`) | **Secret** |
| The SSH private key for the VM | **Secret** |
| The tax data itself | Public, but it has to be **correct**: a wrong rate is the worst thing this project could produce |

## Confidentiality: only the right people see the secrets

### `.env` is never committed

Every password lives in a `.env` file, one per computer, which `connect.py` reads with
`python-dotenv`. The repo only has `.env.example`, with placeholders. `.gitignore` blocks
every kind of secret file:

```
.env      # passwords
*.pem     # RSA keys (Step 28.1)
*.key
*.enc     # passwords encrypted for a teammate (Step 28.1)
```

The VM has its own `.env`, readable only by its owner (`chmod 600`). It holds only the
read-only `tax_api` login, over Cloud SQL's private IP.

### The API's database user can only read

The API never logs in as the admin. It logs in as `tax_api`, which can read the tables and
nothing else (the grants are in [database.md](database.md#cloud-sql-and-the-vm-steps-2627)).
We tried every kind of change as `tax_api` (`INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`,
`DROP TABLE`, `CREATE TABLE`, `CREATE TEMP TABLE`, `CREATE ROLE`, `CREATE DATABASE`,
`GRANT`), and all were refused. So even if someone found a way to make the API run their
SQL, they couldn't change or delete anything.

### Who can reach the servers

| Server | Who can connect | How |
|---|---|---|
| Cloud SQL (port 5432) | SLU's network and our VM only | Authorized network `69.6.96.0/19` on the public IP; the VM uses the private IP inside Google's network |
| The API on the VM (port 8000) | SLU's network only | Firewall rule `port8000`, narrowed from `0.0.0.0/0` (the whole internet) to `69.6.96.0/19` on Dec 14 |
| SSH to the VM (port 22) | Anyone can try, but only with our key | GCP's `default-allow-ssh` rule is open to the internet, but the VM accepts only SSH keys, never passwords |

Database connections to Cloud SQL are encrypted (SSL); Cloud SQL refuses unencrypted ones.

### SSH keys

We log in to the VM with an **ed25519 key pair** made by `ssh-keygen`. The **public** key
was pasted into the VM's settings in the console; the **private** key (`~/.ssh/gcp`) never
leaves the laptop it was made on. Each teammate who needs the VM should make their own key
pair and add their own public key, rather than copying someone else's private key.

### Sharing passwords inside the team (Step 28.1)

Passwords are never sent in plain text: not in a group chat, an email, or a commit. Instead,
each teammate makes an **RSA key pair** with OpenSSL, and the password is encrypted *to* them
with their **public** key. Only their **private** key can decrypt it, and that never leaves
their computer. (On Windows, Git Bash includes `openssl`.)

**1. The teammate makes a key pair** and sends only the public key:

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out cs345_private.pem
chmod 600 cs345_private.pem
openssl pkey -in cs345_private.pem -pubout -out jacobi_public.pem   # send this one
```

**2. Check the public key really came from them.** Someone could swap in their own public
key on the way. Each side prints the key's fingerprint, and you compare them in person or
over a call:

```bash
openssl pkey -pubin -in jacobi_public.pem -outform DER | openssl dgst -sha256
```

**3. Encrypt the password line straight from `.env`**, so it's never in a plain-text file:

```bash
grep '^CLOUDSQL_API_URL=' .env | openssl pkeyutl -encrypt -pubin -inkey jacobi_public.pem \
    -pkeyopt rsa_padding_mode:oaep -out tax_api_for_jacobi.enc
```

Send `tax_api_for_jacobi.enc` any way you like; without the private key it's unreadable.

**4. The teammate decrypts it** and adds the line to their own `.env`:

```bash
openssl pkeyutl -decrypt -inkey cs345_private.pem -pkeyopt rsa_padding_mode:oaep \
    -in tax_api_for_jacobi.enc >> .env
```

Then both sides delete the `.enc` file.

What we checked, with throwaway keys (deleted afterwards):

- The encrypted file doesn't contain the password anywhere.
- The right private key gives back the exact line from `.env`.
- With OAEP padding (`rsa_padding_mode:oaep`), the **wrong** private key fails with an
  error. With OpenSSL's default padding, the wrong key "succeeds" but prints random bytes,
  which is confusing, so we always use OAEP.
- RSA can only encrypt a short message (about 340 bytes with a 3072-bit key), which is why
  we encrypt one `.env` line, not the whole file.

Teammates only get `tax_api`'s password, which can only read. The `postgres` admin
password stays with whoever manages Cloud SQL (least privilege).

### What went wrong once

During Step 26, a script we used to check `.env` printed one line in full, which showed
`tax_api`'s password in an AI assistant's chat. We reset the password in the Cloud SQL
console straight away, so the exposed one no longer works, and every checking script since
prints only variable names and masked URLs (`postgresql://tax_api:****@...`). The lesson:
**a password shown on any screen or in any log counts as leaked, so change it.**

### Known gap

When something goes wrong inside a request, the API answers with status 500 and the
database's own error text (`detail=str(e)`, the pattern from class). That text can include
the database server's address and port, though never a password. A stricter API would log
the error on the server and send only "Internal error"; we kept the class pattern because
the error text helps when debugging.

## Integrity: the data stays correct

- **The sources are pinned.** `data/raw/MANIFEST.md` records the SHA-256 checksum of each
  source file as downloaded on Dec 3. `transform/check_json.py` checks the JSON's checksums
  against the manifest, so data built from a different edition of a source is caught.
- **No SQL injection.** User input only ever reaches the database as a `%s` parameter,
  never pasted into the SQL text. `serve/check_api.sh` (checks 8a–8d) sends injection
  attacks as every parameter (`' OR '1'='1`, `'; DROP TABLE jurisdiction; --`, `%`, `_`) and
  confirms the API treats them as ordinary text: an unknown product gets the default rule,
  an unknown place gets 404, and the tables are unchanged afterwards.
- **The database rejects impossible values.** `store/schema.sql` has CHECK constraints, for
  example: a reporting code is exactly 4 digits, `kind` is `state`, `county`, or `city`, a
  local rate is between 0 and 5, only a city can have a parent county, and a checksum is 64
  hex characters. Primary and foreign keys stop duplicates and orphan rows.
- **Loads are all or nothing.** `store/load.py` loads everything in one transaction and
  commits only after every table's row count matches the JSON, so a failed load leaves the
  old data untouched. The Cloud SQL copy was restored with `--single-transaction` too.
- **The two copies match.** The `md5` fingerprint of every table and the view is identical on
  hopper01 and Cloud SQL, and `serve/check_api.sh` confirms the API gives the same answers
  as psql.

## Availability: the API is there when it's needed

- **Everything can be rebuilt.** `./rebuild.sh` rebuilds the whole database from the raw
  source files in about 5–7 seconds. The raw files and every script are in the repo.
- **There are two copies of the database:** hopper01 (Week 2) and Cloud SQL (Week 3). If
  Cloud SQL were down, the API can run on a laptop against hopper01 by switching
  `DATABASE_URL` in `.env`.
- **The VM and Cloud SQL are stopped when not in use**, to save our credits. The trade-off
  is that the API is down most of the time. Before a demo:
  1. Start Cloud SQL, then the VM, and check the VM's external IP (it can change on every
     start).
  2. Start uvicorn on the VM (the command is in [database.md](database.md#cloud-sql-and-the-vm-steps-2627)).
  3. Load one URL to warm it up; the first request after a start is slow (about 1.3 s), and
     requests are slow (1–2 s) while Debian installs its updates right after boot.
- **Fewer strangers, less load.** Narrowing the firewall to SLU also keeps internet-wide
  scanners from sending junk requests to our small `e2-micro` VM.

## Checking for leaks (Step 28.3)

A password committed even once stays in the git history after it's deleted, and our repo
is public, so we searched **every commit on every branch** (`git log -p --all`, 36 commits
on Dec 14) and every file in the working tree that isn't ignored.

**Our actual passwords.** A short script read the three passwords from `.env` and counted
how often each appears in the history and the files, printing only the counts, never the
passwords. All were **0**, and so were the three server IPs (the repo uses
`<external IP>`-style placeholders instead).

**Anything that looks like a secret.** Anyone can rerun these:

```bash
# A database URL with a password in it, other than the placeholder and the masked form
git log -p --all | grep -E "postgres(ql)?://[^:@/ ]+:[^@ ]+@" | grep -v -E ":(PASSWORD|\*\*\*\*)@" | wc -l
git grep --untracked -E "postgres(ql)?://[^:@/ ]+:[^@ ]+@" -- . | grep -v -E ":(PASSWORD|\*\*\*\*)@" | wc -l

# A private key (SSH or RSA)
git log -p --all | grep -c -E "BEGIN [A-Z ]*PRIVATE KEY"
```

All three print **0**. The only database URLs in the repo are the placeholder
`postgresql://USERNAME:PASSWORD@...` and the masked `postgresql://tax_api:****@...`.

To be sure a check like this would catch a real leak, we also ran it on a made-up leaked line
and a made-up key header, and it flagged both.

Don't search for a real password by typing it into a command: it would end up in your
shell history. Read it from `.env` instead, as the script did.
