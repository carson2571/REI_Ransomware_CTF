#!/usr/bin/env python3
"""Seed the rei1 training container with company data. Runs once at build time.

Self-contained lab; it only ever listens on localhost. All names, numbers and
account values are randomly generated.
"""
import grp
import hashlib
import json
import os
import pwd
import random
import shutil
import tarfile

random.seed(266)  # deterministic so every build is identical

FIRST = ["Avery", "Jordan", "Riley", "Morgan", "Casey", "Taylor", "Quinn", "Rowan",
         "Emerson", "Harper", "Logan", "Skyler", "Parker", "Reese", "Dakota", "Hayden"]
LAST = ["Alder", "Birch", "Cedar", "Dunmore", "Ellery", "Fairbanks", "Graves", "Holt",
        "Ingram", "Juniper", "Kessler", "Lowell", "Marsh", "Norwood", "Oakley", "Pruitt"]
DEPTS = ["Retail", "Warehouse", "Finance", "Engineering", "Marketing", "HR"]

FINANCE = "/srv/finance"
files = {}


def put(path, text):
    files[path] = text


put("README-FINANCE.txt",
    "REI - Finance share\n"
    "Owner: Dana Whitfield (CFO)\n"
    "Classification: CONFIDENTIAL - FINANCIAL\n"
    "Do not copy these files to personal devices.\n")

for q in ("Q1", "Q2", "Q3"):
    rev = random.randint(2_100_000, 2_900_000)
    cogs = int(rev * random.uniform(0.52, 0.6))
    opex = int(rev * random.uniform(0.22, 0.28))
    put(f"2026/{q}-income-statement.csv",
        "line_item,amount_usd\n"
        f"revenue,{rev}\ncost_of_goods_sold,{cogs}\ngross_profit,{rev - cogs}\n"
        f"operating_expenses,{opex}\nnet_income,{rev - cogs - opex}\n")

put("2026/balance-sheet-2026-06-30.csv",
    "account,amount_usd\ncash,1834200\naccounts_receivable,612450\ninventory,2210980\n"
    "accounts_payable,-734100\nline_of_credit,-1500000\nretained_earnings,-2423530\n")

rows = ["employee_id,name,department,annual_salary_usd,bank_routing,bank_account_last4"]
for i in range(1, 41):
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"
    rows.append(f"E{1000 + i},{name},{random.choice(DEPTS)},"
                f"{random.randrange(38_000, 165_000, 500)},"
                f"0{random.randint(10000000, 99999999)},{random.randint(1000, 9999)}")
put("payroll/payroll-2026-10.csv", "\n".join(rows) + "\n")

for n in range(1001, 1006):
    amt = random.randint(800, 48_000)
    put(f"invoices/INV-{n}.txt",
        f"INVOICE INV-{n}\nBill to: Summit Trail Supply Co.\n"
        f"Amount due: ${amt:,}.00\nTerms: Net 30\n")

rows = ["date,description,debit,credit"]
for d in range(1, 31, 3):
    rows.append(f"2026-09-{d:02d},ACH transfer,{random.randint(0, 9000)},{random.randint(0, 15000)}")
put("bank/reconciliation-2026-09.csv", "\n".join(rows) + "\n")

# hidden file - easy to miss with a plain `ls`
put(".q4-forecast-DRAFT.csv",
    "metric,forecast\nrevenue,3150000\nheadcount,44\nnote,board draft - do not circulate\n")

# --- write finance files + a hash manifest (root-only answer key) ----------
uid = pwd.getpwnam("ciso").pw_uid
gid = grp.getgrnam("finance").gr_gid
manifest = {}
for rel, text in files.items():
    full = os.path.join(FINANCE, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(text)
    manifest[rel] = hashlib.sha256(text.encode()).hexdigest()

for root, dirs, fnames in os.walk(FINANCE):
    os.chown(root, uid, gid)
    os.chmod(root, 0o2770)
    for fn in fnames:
        p = os.path.join(root, fn)
        os.chown(p, uid, gid)
        os.chmod(p, 0o660)

os.makedirs("/opt/lab", exist_ok=True)
with open("/opt/lab/manifest.json", "w") as f:
    json.dump(manifest, f, indent=2)
os.chmod("/opt/lab/manifest.json", 0o600)

# --- record the original ciso password hash (for the lockout check) --------
orig_hash = ""
with open("/etc/shadow") as f:
    for line in f:
        if line.startswith("ciso:"):
            orig_hash = line.split(":")[1]
            break
with open("/opt/lab/orig-pw.hash", "w") as f:
    f.write(orig_hash)
os.chmod("/opt/lab/orig-pw.hash", 0o600)

# --- plaintext nightly backup of the finance share (second target) ---------
os.makedirs("/srv/backups", exist_ok=True)
backup = "/srv/backups/finance-nightly-2026-10-28.tar.gz"
with tarfile.open(backup, "w:gz") as t:
    t.add(FINANCE, arcname="finance")
os.chown("/srv/backups", uid, gid)
os.chmod("/srv/backups", 0o2770)
os.chown(backup, uid, gid)
os.chmod(backup, 0o660)
with open("/opt/lab/backup-name", "w") as f:
    f.write(backup)

# --- other shares (flavor / decoys) ----------------------------------------
for path, text in {
    "/srv/marketing/fall-campaign-brief.md": "# Fall campaign\nTheme: First Snow. Launch Nov 10.\n",
    "/srv/marketing/brand-colors.txt": "Slate #5B6770\nSummit #D9822B\nPine #2F5D50\n",
    "/srv/engineering/pos-system-notes.md": "POS terminals run v4.2. Upgrade window: Sundays 2-4am.\n",
}.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o644)

# --- inbox -----------------------------------------------------------------
home = "/home/ciso"
shutil.copytree("/opt/lab/inbox", os.path.join(home, "inbox"))
for root, dirs, fnames in os.walk(home):
    os.chown(root, uid, uid)
    for fn in fnames:
        os.chown(os.path.join(root, fn), uid, uid)

print(f"Seeded {len(files)} finance files.")
