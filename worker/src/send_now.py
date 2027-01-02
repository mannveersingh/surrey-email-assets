"""Dashboard "Send" button (Mannveer, 2 Jan 2027): send any email again, any time, with fresh Zoho data.

  python src/send_now.py --request <id>      (workflow send-now.yml, started by the dashboard Emails page)

The request itself (which email, to whom, who clicked) is a private row `send_now:<id>` in Supabase worker_state, so the
public Actions log never shows it. Progress is written back to the same row and shown in the dashboard.

A dashboard send NEVER changes anything else: no warning level, no 3 PM log, no filing log, no sent log. So it can never
give a second warning, and the normal email still goes out at its own time. Rules that stay:
  * level 3+ warnings still go only to Mannveer as a draft (runbook 0.5); termination letters cannot be sent from here
  * people who were absent / on leave on the report day get no staff email; on a result day that branch is left out
  * the subject ends with " – Updated 5:20 PM", so everybody sees which email is the newest
"""
import argparse, re, sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import run as RUN, state as S, targets as T, themes as TH
from zoho import Zoho

# dashboard key -> (run mode, office, start of the send key). The same keys are in S-dashboard apps/web/lib/emailTemplates.ts
TEMPLATES = {
    "india_staff":      ("staff", "india", "staff:"),
    "branch_ludhiana":  ("staff", "india", "branch:ludhiana:"),
    "branch_karnal":    ("staff", "india", "branch:karnal:"),
    "india_3pm":        ("reminder", "india", "reminder:"),
    "canada_staff":     ("staff", "canada", "staff:"),
    "branch_surrey":    ("staff", "canada", "branch:surrey_canada:"),
    "canada_3pm":       ("reminder", "canada", "reminder:"),
    "boss":             ("boss", "canada", "boss:"),
    "filing":           ("filing", "india", "filing:"),
    "filing_4pm":       ("filing4pm", "india", "filing4pm:"),
    "filing_head":      ("filing", "india", "filinghead:"),
    "filing_evening":   ("filingevening", "india", "filingevening:"),
    "marketing":        ("marketing", "india", "marketing:"),
    "preview":          ("preview", "india", "preview:"),
}
PERSONAL = {"india_staff", "india_3pm", "canada_staff", "canada_3pm", "filing", "filing_4pm"}     # can go to one person
MAX_AGE = timedelta(minutes=30)          # an old request is never sent (e.g. somebody re-runs an old Action)


class Manual:
    def __init__(self, req, save):
        self.req, self._save, self.sent, self.drafts = req, save, 0, 0
        self.prefix, self.person = TEMPLATES[req["template"]][2], req.get("person") or None

    def wants(self, key):
        return key.startswith(self.prefix) and (not self.person or key.split(":")[-1] == self.person)

    def done(self, draft=False):
        self.sent += not draft
        self.drafts += draft
        self._save(sent=self.sent, drafts=self.drafts)

    def send(self, z, cfg, key, to, subject, html, cc, tz, log):
        subject += " – Updated " + datetime.now(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0")
        test = cfg["test_mode"]
        if test:
            subject, to, cc = "[TEST] " + subject, cfg["test_to"], None
        mid = z.send(to, subject, RUN.minify(html), cc)
        RUN.log_to_dashboard(key, to, cc, subject, html, mid, test)
        self.done(); print("SENT (dashboard):", log)
        return "resent"                  # never "sent": only the normal daily send may change warning levels

    def draft(self, z, cfg, key, to, cc, subject, html, tz, log):
        if not self.wants(key):
            return "skipped"
        banner = ('<div style="background:#FDE2E3;padding:10px 12px;font:13px Arial;border-bottom:2px solid #C8102E">'
                  f'<b>DRAFT – NOT SENT. Warning level 3 or higher needs management approval.</b><br>Would go to: {to}'
                  + (f' · CC: {cc}' if cc else '') + '</div>')
        html = re.sub(r"(<body[^>]*>)", r"\1" + banner, html, count=1)
        z.send(cfg["test_to"], "[DRAFT – NOT SENT] " + subject, RUN.minify(html), None)
        self.done(draft=True); print("SENT (dashboard):", log)
        return "resent"


def boss_day(now):
    """The boss report covers the same day (sent 6 PM PT). Asked before 9 AM in Surrey = the last finished working day."""
    d = now.date()
    if now.hour < 9:
        d -= timedelta(days=1)
    while d.weekday() == 6:
        d -= timedelta(days=1)
    return d.isoformat()


def execute(req, save, dry=False):
    mode, office, _ = TEMPLATES[req["template"]]
    if req["to"] not in ("team", "me") or (req["template"] == "preview" and req["to"] != "me"):
        raise ValueError("This email cannot be sent to the team")
    if req.get("person") and req["template"] not in PERSONAL:
        raise ValueError("This email does not go to single people")
    cfg = RUN.cfg_load()
    T.load(cfg)
    now = datetime.now(ZoneInfo(cfg["offices"][office]["tz"]))
    man = Manual(req, save)
    args = SimpleNamespace(mode=mode, office=office, day=boss_day(now) if mode == "boss" else None, dry=dry, force=True,
                           copy=req["to"] == "me", phase=None, result_only=False, window=None, manual=man)
    if not man.prefix.startswith("staff:"):
        cfg.setdefault("writer", {})["enabled"] = False        # the personal AI text is only in the staff emails
    TH.setup(cfg, now.date(), save=False)
    z = Zoho(cfg)
    if mode == "marketing":
        import marketing as MK; MK.run(args, cfg, z, RUN.send, RUN.label)
    elif mode == "filingevening":
        import filing_head as FH; FH.run_evening(args, cfg, z, RUN.send, RUN.label)
    elif mode in ("filing", "filing4pm"):
        import filing as FL; FL.run(args, cfg, z, RUN.send, RUN.label, "daily" if mode == "filing" else "4pm")
    else:
        {"staff": RUN.run_staff, "reminder": RUN.run_reminder, "preview": RUN.run_preview, "boss": RUN.run_boss}[mode](args, cfg, z)
    return man


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--request", required=True)
    rid = ap.parse_args().request
    if not re.fullmatch(r"[0-9a-f-]{36}", rid):
        sys.exit("Bad request id")
    name = f"send_now:{rid}"
    req = S.load(name, None)
    if not req or req.get("status") != "queued" or req.get("template") not in TEMPLATES:
        sys.exit("No open request with this id – nothing sent")     # also stops a re-run of the same Action
    iso = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")

    def save(**kv):
        req.update(kv, updated=iso()); S.save(name, req)
    if datetime.now(timezone.utc) - datetime.fromisoformat(req["at"].replace("Z", "+00:00")) > MAX_AGE:
        save(status="failed", message="The request was older than 30 minutes, so nothing was sent. Please click Send again.")
        sys.exit("Request too old – nothing sent")
    save(status="running", sent=0, drafts=0)
    try:
        man = execute(req, save)
    except (Exception, SystemExit) as e:
        # private row only: an error text can hold record data, the Actions log is public
        save(status="failed", message=f"Stopped after {req.get('sent', 0)} email(s): {type(e).__name__}: {str(e)[:200]}")
        sys.exit(f"Dashboard send failed: {type(e).__name__}")
    if man.sent or man.drafts:
        save(status="done", message="")
    else:
        save(status="done", message="Nothing was sent: nobody in this email had to get it (absent, on leave, or a result day).")
    print(f"Dashboard send finished: {man.sent} sent, {man.drafts} draft(s) to Mannveer")


if __name__ == "__main__":
    main()
