"""One-off READ-ONLY check (Mannveer, 23 Dec 2026): who is in the Zoho role "Sales and Filings Coordinator"?

Reads Zoho CRM users (all statuses) and lists everyone whose role name contains "coordinator" or "filing",
plus every role name/id in Zoho. The public Actions log shows only counts: the list itself is encrypted
with tools/role_check_cert.pem (openssl cms) and only the holder of the private key can read it.
Nothing is written to Zoho, Supabase or anywhere else, and no email is sent.
"""
import os, subprocess, sys, base64, collections, requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from zoho import Zoho  # noqa: E402
import yaml  # noqa: E402

cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")))
z = Zoho(cfg)
users, page = [], 1
while True:
    r = requests.get(f'{z.c["crm_api"]}/users', headers=z._h(),
                     params={"type": "AllUsers", "page": page, "per_page": 200}, timeout=60)
    r.raise_for_status(); j = r.json()
    users += j.get("users", [])
    if not j.get("info", {}).get("more_records"):
        break
    page += 1

roles = collections.Counter()
hits = []
for u in users:
    ro = u.get("role") or {}
    roles[(ro.get("name") or "", ro.get("id") or "")] += 1
    if any(w in (ro.get("name") or "").lower() for w in ("coordinator", "filing")):
        hits.append(f'{u.get("full_name","")} | {u.get("email","")} | {ro.get("name","")} | role id {ro.get("id","")} | {u.get("status","")}')

text = "MATCHING USERS (role name contains 'coordinator' or 'filing'):\n" + ("\n".join(sorted(hits)) or "(none)")
text += "\n\nALL ROLES (name | id | users):\n" + "\n".join(f"{n} | {i} | {c}" for (n, i), c in sorted(roles.items()))
enc = subprocess.run(["openssl", "cms", "-encrypt", "-aes256", "-binary", "-outform", "DER",
                      os.path.join(os.path.dirname(__file__), "role_check_cert.pem")],
                     input=text.encode(), capture_output=True, check=True).stdout
print(f"Users read: {len(users)} · roles: {len(roles)} · matching users: {len(hits)}")
print("ENCRYPTED-RESULT-BEGIN")
print(base64.b64encode(enc).decode())
print("ENCRYPTED-RESULT-END")
