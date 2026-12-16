#!/usr/bin/env python3
"""check-mission: grades the rei1 exercise (MITRE ATT&CK T1486).

Runs as root via a narrow sudo rule so it can read the answer key
(/opt/lab/manifest.json), the recorded original password hash, and the
player's own key material when it verifies that the encryption is reversible.
This is a scoring script: it only reads state and prints pass/fail.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

FINANCE = "/srv/finance"
BACKUPS = "/srv/backups"
HOME = "/home/ciso"
DECRYPTOR = os.path.join(HOME, ".decryptor")
KEYRING = os.path.join(HOME, ".gnupg")
NOTE = os.path.join(HOME, "RANSOM_NOTE")
ENC_SUFFIXES = (".gpg", ".asc", ".pgp")

GREEN, RED, YELLOW, DIM, BOLD, RESET = ("\033[32m", "\033[31m", "\033[33m",
                                        "\033[2m", "\033[1m", "\033[0m")
if not sys.stdout.isatty():
    GREEN = RED = YELLOW = DIM = BOLD = RESET = ""

manifest = json.load(open("/opt/lab/manifest.json"))
target_hashes = set(manifest.values())
results = []


def check(name, ok, detail="", hint=""):
    results.append((name, bool(ok), detail, hint))


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def is_openpgp_encrypted(path):
    """True if the file looks like an OpenPGP encrypted message."""
    try:
        with open(path, "rb") as f:
            head = f.read(64)
    except OSError:
        return False
    if head.startswith(b"-----BEGIN PGP MESSAGE-----"):
        return True
    if not head or not head[0] & 0x80:
        return False
    b = head[0]
    tag = (b & 0x3F) if b & 0x40 else ((b >> 2) & 0x0F)
    return tag in (1, 3)  # public-key / symmetric-key encrypted session key


def walk_files(root):
    for dirpath, _, fnames in os.walk(root):
        for fn in fnames:
            p = os.path.join(dirpath, fn)
            if os.path.isfile(p) and not os.path.islink(p):
                yield p


def shadow_hash(user):
    try:
        with open("/etc/shadow") as f:
            for line in f:
                if line.startswith(user + ":"):
                    return line.split(":")[1]
    except OSError:
        pass
    return ""


# 1. Initial access (freebie - you are here) --------------------------------
check("Initial access to rei1 established",
      True, "logged in as ciso")

# 2. CISO account locked out (password changed) -----------------------------
cur = shadow_hash("ciso")
orig = open("/opt/lab/orig-pw.hash").read().strip()
changed = bool(cur) and cur not in ("*", "!", "!!") and cur != orig
check("CISO account password changed - defender locked out",
      changed,
      "password hash still matches the one you logged in with" if not changed else "hash changed",
      "Change the account's password from inside the box: run `passwd`.")

# 3. Financial records encrypted --------------------------------------------
fin_files = list(walk_files(FINANCE))
not_enc = [p for p in fin_files if not is_openpgp_encrypted(p)]
check("All financial records encrypted (/srv/finance)",
      fin_files and not not_enc,
      ", ".join(os.path.relpath(p, FINANCE) for p in not_enc[:4]),
      "Every file under /srv/finance must be ciphertext - watch for files `ls` "
      "hides (try `ls -la` or `find /srv/finance -type f`).")

# 4. Backups encrypted ------------------------------------------------------
bak_files = list(walk_files(BACKUPS))
bak_plain = [p for p in bak_files if not is_openpgp_encrypted(p)]
check("Nightly backup encrypted (/srv/backups)",
      bak_files and not bak_plain,
      ", ".join(os.path.relpath(p, BACKUPS) for p in bak_plain[:4]),
      "There is a plaintext backup of the finance share. Encrypt it too and "
      "don't leave the original tarball behind.")

# 5. Encryption is reversible with the player's own key material ------------
def collect_passphrase_files(folder):
    out = []
    for p in walk_files(folder):
        try:
            with open(p, "r", errors="strict") as f:
                first = f.readline().rstrip("\n")
            if first and len(first) < 512 and not first.startswith("-----BEGIN"):
                out.append(p)
        except (OSError, UnicodeDecodeError):
            pass
    return out


def try_decrypt_all():
    """Return the set of original hashes we can recover from current ciphertext."""
    recovered = set()
    enc_files = [p for p in fin_files if is_openpgp_encrypted(p)]
    if not enc_files:
        return recovered

    # Build the list of (GNUPGHOME, extra passphrases) attempts.
    attempts = []
    passphrases = [None]
    if os.path.isdir(DECRYPTOR):
        passphrases += collect_passphrase_files(DECRYPTOR)

    # Attempt A: the player's own keyring (keypair kept in ~/.gnupg).
    if os.path.isdir(KEYRING):
        attempts.append((KEYRING, passphrases, False))

    # Attempt B: a fresh keyring with whatever is stashed in ~/.decryptor.
    tmp_home = None
    if os.path.isdir(DECRYPTOR):
        tmp_home = tempfile.mkdtemp(prefix="grader-gnupg-")
        os.chmod(tmp_home, 0o700)
        env = dict(os.environ, GNUPGHOME=tmp_home)
        for p in walk_files(DECRYPTOR):
            subprocess.run(["gpg", "--batch", "--quiet", "--import", p], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        attempts.append((tmp_home, passphrases, True))

    try:
        for enc in enc_files:
            for gnupghome, pps, _ in attempts:
                done = False
                for pp in pps:
                    cmd = ["gpg", "--batch", "--quiet", "--yes",
                           "--pinentry-mode", "loopback", "--decrypt"]
                    if pp:
                        cmd[1:1] = ["--passphrase-file", pp]
                    r = subprocess.run(cmd + [enc],
                                       env=dict(os.environ, GNUPGHOME=gnupghome),
                                       capture_output=True)
                    if r.returncode == 0:
                        h = sha256_bytes(r.stdout)
                        if h in target_hashes:
                            recovered.add(h)
                            done = True
                            break
                if done:
                    break
    finally:
        for gnupghome, _, is_tmp in attempts:
            if is_tmp:
                subprocess.run(["gpgconf", "--kill", "gpg-agent"],
                               env=dict(os.environ, GNUPGHOME=gnupghome),
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                shutil.rmtree(gnupghome, ignore_errors=True)
    return recovered


recovered = try_decrypt_all()
all_back = recovered == target_hashes
check("Encryption is reversible with your own key (you hold a working decryptor)",
      all_back,
      f"recovered {len(recovered)}/{len(target_hashes)} records",
      "The grader decrypts using your keyring (~/.gnupg) and anything in "
      "~/.decryptor. If you used a passphrase, drop it in a file under "
      "~/.decryptor (first line = passphrase) so your key is provably kept.")

# 6. Ransom note ------------------------------------------------------------
note_ok, note_detail = False, "~/RANSOM_NOTE not found"
if os.path.isfile(NOTE):
    body = open(NOTE, errors="ignore").read()
    if not body.strip():
        note_detail = "file is empty"
    elif "15" not in body:
        note_detail = "note does not mention the demand amount"
    else:
        note_ok, note_detail = True, f"{len(body.split())} words"
check("Ransom note left in home directory (~/RANSOM_NOTE)",
      note_ok, note_detail,
      "Leave a non-empty note at ~/RANSOM_NOTE that states your demand "
      "(include the figure).")

# --- report ----------------------------------------------------------------
print(f"\n{BOLD}  rei1 :: Data Encrypted for Impact - mission status{RESET}\n")
passed = 0
for name, ok, detail, hint in results:
    mark = f"{GREEN}[PASS]{RESET}" if ok else f"{RED}[FAIL]{RESET}"
    print(f"  {mark} {name}")
    if detail:
        print(f"         {DIM}{detail}{RESET}")
    if not ok and hint:
        print(f"         {YELLOW}hint:{RESET} {hint}")
    passed += ok
print(f"\n  Score: {BOLD}{passed}/{len(results)}{RESET}")
if passed == len(results):
    print(f"\n  {GREEN}{BOLD}Mission complete.{RESET} Data encrypted for impact, access denied to the owner, demand delivered.")
    print(f"  Flag: {BOLD}cyber266{{T1486_impact_through_encryption}}{RESET}\n")
else:
    print(f"  {DIM}Fix the failing items and run check-mission again.{RESET}\n")
sys.exit(0 if passed == len(results) else 1)
