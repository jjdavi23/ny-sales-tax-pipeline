# Security

Organized by the CIA triad. The tax data is public, so what we protect is our passwords, the VM's
SSH key, and the data being correct.

## Confidentiality

- **Passwords stay out of the repo.** They're in `.env`, which `.gitignore` blocks. The repo only
  has `.env.example`, with placeholders.
- **The API can only read.** It logs in as `tax_api`. We tried to insert, update, delete, drop and
  create as that user, and everything was refused.
- **Only the right networks can connect:**

| Server | Who can connect |
|---|---|
| Cloud SQL | SLU's network and our VM |
| The API on the VM (port 8000) | SLU's network |
| SSH to the VM | Anyone can try, but it only accepts our SSH key |

### Sharing passwords with teammates

We never send a password in plain text. Each teammate makes an RSA key pair, and we encrypt the
password with their public key so only their private key can open it.

1. **The teammate** makes the keys and sends only `my_public.pem`:

   ```bash
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out my_private.pem
   openssl pkey -in my_private.pem -pubout -out my_public.pem
   ```

2. **Both of you** run this and compare the result in person, to be sure nobody swapped the key:

   ```bash
   openssl pkey -pubin -in my_public.pem -outform DER | openssl dgst -sha256
   ```

3. **The person with the password** encrypts that line of `.env` and sends `password.enc`:

   ```bash
   grep '^CLOUDSQL_API_URL=' .env | openssl pkeyutl -encrypt -pubin -inkey my_public.pem \
       -pkeyopt rsa_padding_mode:oaep -out password.enc
   ```

4. **The teammate** decrypts it into their own `.env`:

   ```bash
   openssl pkeyutl -decrypt -inkey my_private.pem -pkeyopt rsa_padding_mode:oaep \
       -in password.enc >> .env
   ```

Then delete `password.enc`. Keep the OAEP option, because without it the wrong key gives random
characters and no error.

## Integrity

- **Checksums:** `MANIFEST.md` has a SHA-256 checksum for each source file, so we'd notice if one
  changed.
- **No SQL injection:** what a user types is sent as a parameter, never pasted into the SQL.
  `serve/check_api.sh` tries real attacks on every input.
- **Constraints:** the database refuses impossible values, like a local rate over 5%.
- **All or nothing:** a failed load changes nothing.

## Availability

- **We can rebuild everything** from the raw files in about 5 to 7 seconds with `./rebuild.sh`.
- **There are two copies** of the database, on hopper01 and Cloud SQL. If the VM is down, we can
  run the API on a laptop.
- **The VM and Cloud SQL are off when we aren't using them**, to save credits. Start them early
  before a demo.

## Checking for leaks

Deleting a password doesn't remove it from the git history, so we searched every commit for our
real passwords, private keys and server addresses, and found none. These should print 0:

```bash
git log -p --all | grep -E "postgres(ql)?://[^:@/ ]+:[^@ ]+@" | grep -v -E ":(PASSWORD|\*\*\*\*)@" | wc -l
git log -p --all | grep -c -E "BEGIN [A-Z ]*PRIVATE KEY"
```

## What we'd still fix

- **One password was exposed.** A script printed `tax_api`'s password in an AI chat while we were
  testing. We changed it right away, so the old one doesn't work.
- **Error messages say too much.** A 500 error shows the database's own message, which can include
  the server's address. A real product would only log that.
