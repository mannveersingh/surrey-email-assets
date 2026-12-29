"""One-off notice approved by Mannveer (29 Dec 2026). All private content comes from a temporary secret; the log shows no names."""
import os, sys, json
from datetime import datetime
H = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(H, "..", "src"))
from zoho import Zoho
import state as S, yaml, run as R
cfg = yaml.safe_load(open(os.path.join(H, "..", "config", "settings.yaml")))
p = json.loads(os.environ["NOTICE_PAYLOAD"]); uid = p["uid"]
key = f"notice-correction:2026-12-29:{uid}"
if S.already_sent(key):
    sys.exit("already sent - nothing done")
z = Zoho(cfg)
z.token()                                     # stop before any write if the mail login does not work
s = S.load("strike_log.json", None)
cur = s[uid]["level"]
if cur == p["from_level"]:
    before = json.loads(json.dumps(s))
    s[uid]["level"] = p["to_level"]
    S.save("strike_log.json", s)
    s = S.load("strike_log.json", None)
    before[uid]["level"] = p["to_level"]
    assert s == before, "saved state differs from the expected state"
elif cur != p["to_level"]:
    sys.exit("unexpected saved value - nothing done")
print("state ok")
mid = z.send(p["to"], p["subject"], R.minify(p["html"]), p["cc"])
S.mark_sent(key, {"to": p["to"], "cc": p["cc"], "subject": p["subject"], "messageId": mid, "at": datetime.utcnow().isoformat()})
R.log_to_dashboard("staff:" + key, p["to"], p["cc"], p["subject"], p["html"], mid, False)
import time; time.sleep(4)
hit = [m for m in z.sent_since(int((time.time() - 600) * 1000)) if p["to"] in m["to"] and "Correction" in m["subject"]]
print("sent:", bool(mid), "| in Sent folder:", len(hit))
