"""One-off READ-ONLY check (24 Dec 2026): in which time zone does Zoho People return the Canada staff's check-in/out?
Compares raw attendance with CRM activity. Result is encrypted in the public log. Writes nothing, sends nothing."""
import os, subprocess, sys, base64, json, requests
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo
H = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(H, "..", "src"))
from zoho import Zoho
import data as D, yaml
cfg = yaml.safe_load(open(os.path.join(H, "..", "config", "settings.yaml")))
z = Zoho(cfg); pt = ZoneInfo("America/Vancouver")
us = D.users(z, cfg, "canada") if hasattr(D, "users") else D.staff(z, cfg, "canada")
mails = {u["email"]: u for u in us}
end = datetime.now(ZoneInfo("Asia/Kolkata")).date(); start = end - timedelta(days=14)
f = lambda d: d.strftime("%d-%b-%Y")
r = requests.get(f'{z.c["people_api"]}/people/api/attendance/getUserReport', headers=z._h(),
                 params={"sdate": f(start), "edate": f(end), "dateFormat": "dd-MMM-yyyy", "startIndex": 1}, timeout=60)
r.raise_for_status(); res = r.json().get("result") or r.json().get("response", {}).get("result", [])
if isinstance(res, dict): res = res.get("result", [])
out = ["now PT " + datetime.now(pt).isoformat(), f"people rows {len(res)}"]
n = 0
for row in res:
    e = row.get("employeeDetails", {}); m = (e.get("mail id") or "").lower()
    if m not in mails: continue
    n += 1; uid = mails[m]["id"]; out.append("\n## " + json.dumps(e))
    a = D.iso(datetime.combine(start, dtime(0), pt)); b = D.iso(datetime.now(pt))
    ev = []
    for mod in ("Notes", "Calls", "Tasks", "Leads", "Deals"):
        try: ev += [D.P(x["Created_Time"]).astimezone(pt) for x in z.coql(f"select Created_Time from {mod} where (Created_By = '{uid}' and Created_Time between '{a}' and '{b}')")]
        except Exception as x: out.append(f"{mod} {type(x).__name__}")
    for day, det in sorted((row.get("attendanceDetails") or {}).items()):
        g = sorted(x for x in ev if x.date().isoformat() == day)
        out.append(day + " " + json.dumps(det) + " | CRM PT " + (f"{g[0]:%H:%M}-{g[-1]:%H:%M} ({len(g)})" if g else "-"))
enc = subprocess.run(["openssl", "cms", "-encrypt", "-aes256", "-binary", "-outform", "DER", os.path.join(H, "att_check_cert.pem")],
                     input="\n".join(out).encode(), capture_output=True, check=True).stdout
print(f"Canada staff {len(us)}, matched {n}"); print("ENC-BEGIN"); print(base64.encodebytes(enc).decode()); print("ENC-END")
