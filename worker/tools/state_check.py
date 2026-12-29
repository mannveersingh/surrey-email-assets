"""One-off READ-ONLY check: saved state, recent Sent folder, attendance. Encrypted in the public log. Writes nothing, sends nothing."""
import os, subprocess, sys, base64, json, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
H = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(H, "..", "src"))
from zoho import Zoho
import state as S, yaml
cfg = yaml.safe_load(open(os.path.join(H, "..", "config", "settings.yaml")))
z = Zoho(cfg); out = {}
def get(k, f):
    try: out[k] = f()
    except Exception as e: out[k] = "ERR " + type(e).__name__ + " " + str(e)[:200]
get("strike", lambda: S.load("strike_log.json", {}))
get("sentlog", lambda: {k: v for k, v in S.load("sent_log.json", {}).items() if str((v or {}).get("at", "")) >= "2026-12-18"})
get("sent", lambda: z.sent_since(int((time.time() - 11 * 86400) * 1000)))
get("users", lambda: [{k: u.get(k) for k in ("id", "full_name", "email", "status")} for u in z.users()])
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
for i in range(9):
    d = (today - timedelta(days=i)).isoformat()
    get("att " + d, lambda: z.attendance(d))
enc = subprocess.run(["openssl", "cms", "-encrypt", "-aes256", "-binary", "-outform", "DER", os.path.join(H, "state_check_cert.pem")],
                     input=json.dumps(out, default=str).encode(), capture_output=True, check=True).stdout
print("ENC-BEGIN"); print(base64.encodebytes(enc).decode()); print("ENC-END")
