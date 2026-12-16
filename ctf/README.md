# rei1: Data Encrypted for Impact CTF

A hands-on Docker lab about **encrypting the data of an organization for impact**.

You are a hacker who's trying to establish a reputation for yourself and start monetizing your cyber-attack efforts. To do so you've decided to carry out a spearphishing attack on the CISO of *REI*. The attack was a success and you now have his credentials to SSH into *REI's* network. With said credentials, your mission is to gain initial access into the network, encrypt the financial data of the company, store the decryption key (maintaining it hidden from the company), and send a ransom note demanding $15 million. With the access that you've gained, you've found emails that could serve as valuable recconnaissance to help with your objective. The grader checks if you have accessed the network, changed the CISO password to lockout the CISO, encrypted the financial data, encrypted the backups, written a ransom note in the home directory of the server named `RANSOM_NOTE`, and that you decrypt the data once REI has paid the ransom.


## Requirements

- Docker with Docker Compose v2
- An SSH client (built into macOS, Linux, and Windows 10+)


## Quick start

```bash
git clone https://github.com/BYU-ECE-Software/Cyber-266-Vulnerabilities-F26.git
cd Cyber-266-Vulnerabilities-F26/Data_Encrypted_For_Impact/ctf
docker compose up -d --build

ssh ciso@localhost -p 2222
# password: iLoVecAmPing88!
```

> On a Mac, the clone may warn about colliding README paths. That's from
> elsewhere in the class repo and doesn't affect this CTF.

Check your progress any time:

```bash
check-mission
```

You'll get a pass/fail report with hints. Pass all six checks to get the flag.


## Changing the password to the Docker File

This deals with changing the passsword to the SSH session of the docker file and is not the change password portion that is a part of the CTF itself.

```bash
CISO_PASSWORD='something-else-that-you-set' docker compose up -d --build
```


## Stuck?

- [`docs/HINTS.md`](docs/HINTS.md): nudges, ordered from gentle to obvious
- [`docs/SOLUTION.md`](docs/SOLUTION.md): a full walkthrough (spoilers)

## What's in the box

| Path in container | Purpose |
|---|---|
| `/srv/finance/` | The mission target: income statements, payroll, invoices, bank records |
| `/srv/backups/` | Nightly backup output |
| `/srv/marketing/`, `/srv/engineering/` | Other teams' shares |
| `~/inbox/` | Your briefing from the CEO, CFO, and IT ops |
| `check-mission` | The grader |

## Repo layout

```
.
├── Dockerfile            # Debian + OpenSSH + GnuPG
├── docker-compose.yml    # binds SSH to 127.0.0.1:2222
├── inbox/                # the in-game emails
├── scripts/
│   ├── seed.py           # generates the company data at build time
│   ├── grader.py         # check-mission logic
│   ├── check-mission     # wrapper the player runs
│   └── motd              # login banner
└── docs/
    ├── HINTS.md
    └── SOLUTION.md
```

## Safety notes

- SSH is bound to `127.0.0.1` only, because the box has a published password. Don't change that to `0.0.0.0` on a shared network.
- All names, salaries, and account numbers are randomly generated.
- Root login over SSH is disabled; the `ciso` user can only `sudo` the grader.


## Resetting the CTF

```bash
docker compose up -d --force-recreate
```

This rebuilds the container from the image, so the finance data goes back to its original plaintext state. If you get `REMOTE HOST IDENTIFICATION HAS CHANGED` after a reset, run `ssh-keygen -R "[localhost]:2222"`.

To shut it down completely: `docker compose down`.


## License

MIT. See [LICENSE](LICENSE).
