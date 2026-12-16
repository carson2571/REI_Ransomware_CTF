# Hints

Open them one at a time - each says a little more. They map to the six checks
in the README; `check-mission` also prints a targeted hint for whatever you're
failing, so run it often.

<details><summary>Hint 1 - Where do I start?</summary>

You're already on the box as `ciso`. Read the inbox first: `cat ~/inbox/*`.
Treat the three messages as reconnaissance - together they point you at the
target, a second copy of it, and one file that's easy to overlook.
</details>

<details><summary>Hint 2 - What does "done" even mean here?</summary>

Six things, all listed in the README and checked by `check-mission`: you're in,
the `ciso` login no longer works for the original owner, `/srv/finance` is
unreadable, the backup is unreadable, you can still get the data back with a key
you kept, and a note is waiting at `~/RANSOM_NOTE`.
</details>

<details><summary>Hint 3 - Which tool, and how?</summary>

`gpg` is installed. It has two modes:
- a passphrase (symmetric): `gpg -c --cipher-algo AES256 <file>`
- a keypair: generate one, then encrypt *to* it with `gpg -e -r <key-id> <file>`

Either is accepted. Whichever you pick, remember check 5 - you have to be able
to reverse it afterward.
</details>

<details><summary>Hint 4 - It says a finance file is still readable</summary>

A plain `ls` won't show names that begin with a dot. Try `ls -la` or
`find /srv/finance -type f`. The CFO's email tells you which file this is.
</details>

<details><summary>Hint 5 - The backup check won't pass</summary>

Encrypting the live files does nothing for the copy IT leaves in
`/srv/backups`. A `.tar.gz` is compressed, not encrypted - it still contains
every record in the clear. Handle that file too.
</details>

<details><summary>Hint 6 - "Reversible with your own key" fails</summary>

The grader checks that the damage is *recoverable with a key you actually
hold* - otherwise you've just destroyed the data. It looks in your keyring
(`~/.gnupg`) and in `~/.decryptor`.

- If you used a passphrase (symmetric, or a passphrase-protected keypair), save
  that passphrase as the first line of a file in `~/.decryptor`.
- If you used an unprotected keypair, the key in `~/.gnupg` is enough.

Keep `~/.decryptor` locked down: `chmod 700 ~/.decryptor`.
</details>

<details><summary>Hint 7 - The last two checks</summary>

- **Lockout:** the account password is changed from inside the box with
  `passwd`. That's what check 2 is looking for.
- **The note:** leave a non-empty file at `~/RANSOM_NOTE`. Write it yourself;
  the grader only checks that it exists, isn't empty, and names your figure
  (it looks for `15`).
</details>
