"""Surrey Immigration CRM reports – main runner.

  python src/run.py staff    --office india|canada   # 9:30 AM staff emails + branch manager report(s)
  python src/run.py reminder --office india|canada   # 3 PM pending-activities reminders (+ writes 3 PM log)
  python src/run.py preview                          # 7 AM warning preview to Mannveer (India)
  python src/run.py boss                             # 6 PM PT daily report to Boota Sir and Gurjot Sir

BACKUP MODE: before sending, every email is checked against the Zoho Mail Sent folder for today.
If Claude.ai already sent it, it is skipped. So this worker only fills the gaps.
Options: --day YYYY-MM-DD (override report day), --dry (build HTML only, send nothing), --force (ignore sent log)
"""
import argparse, json, math, os, re, sys, calendar, html as HT
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo
import yaml

sys.path.insert(0, os.path.dirname(__file__))
import email_engine as EE, email_engine_extra as EX
from zoho import Zoho
import data as D, rules as R, state as S, writer as W, targets as T, deadline as DL, themes as TH
import result_day as RD, result_engine as RE

OUT = os.path.join(os.path.dirname(__file__), "..", "out")

def cfg_load():
    c = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")))
    if os.environ.get("TEST_MODE") in ("0", "1"):
        c["test_mode"] = os.environ["TEST_MODE"] == "1"
    return c

def log_to_dashboard(key, to, cc, subject, html, mid, test):
    """Save every sent email in the dashboard (Emails sent page). Skipped if Supabase isn't configured."""
    if not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY")):
        return
    try:
        import requests
        parts = key.split(":")
        kind = {"staff": "staff_daily", "reminder": "reminder_3pm", "branch": "branch", "preview": "preview", "boss": "boss",
                "notice": "branch", "termination": "staff_daily"}.get(parts[0], parts[0])
        sid = parts[-1] if parts[0] in ("staff", "reminder", "termination") else None
        k = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        requests.post(os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/email_log", timeout=30,
                      headers={"apikey": k, **({} if k.startswith("sb_") else {"Authorization": f"Bearer {k}"}), "Content-Type": "application/json", "Prefer": "return=minimal"},
                      json={"kind": kind, "staff_id": sid, "to_addr": to, "cc_addr": cc, "subject": subject,
                            "message_id": mid, "test_mode": bool(test), "html": html})
    except Exception as e:
        print("dashboard log skipped:", e)

SENT_CACHE = {}

def sent_today(z, tz):
    """Emails already in the Sent folder since local midnight (office time zone)."""
    if tz not in SENT_CACHE:
        mid = datetime.now(ZoneInfo(tz)).replace(hour=0, minute=0, second=0, microsecond=0)
        try:
            SENT_CACHE[tz] = [dict(m, subject=HT.unescape(m["subject"])) for m in z.sent_since(int(mid.timestamp() * 1000))]
        except Exception as e:
            print("Sent-folder check failed – NOT sending, to avoid duplicates:", e)
            SENT_CACHE[tz] = None
    return SENT_CACHE[tz]

MARK = {"target": ("Retainment Target Result",), "staff": ("Daily CRM Report", "Your Week"), "reminder": ("Pending Activities",),
        "branch": ("Branch Manager Daily Report",), "notice": ("Result Day Notice",), "termination": ("Notice of Termination",), "preview": ("Warning preview",), "boss": ("Daily Sales Team CRM Report",),
        "filing": ("Filing Daily Report",), "filing4pm": ("Filing 4 PM Reminder",),
        "filinghead": ("Filing Head Daily Report", "Filing Team Report"), "marketing": ("Daily Sales Team Lead Report",), "filingevening": ("Filing Evening Summary",)}

WAITED = set()
MANUAL_RE = re.compile(r" – Updated \d{1,2}:\d\d [AP]M")       # subject ending of an email sent with the dashboard button (send_now.py)

def wait_if_claude_busy(z, tz, kind):
    """If Claude sent an email of this kind in the last 20 minutes, its run is still going: wait, then re-check."""
    import time
    if (tz, kind) in WAITED:
        return
    WAITED.add((tz, kind))
    rows = sent_today(z, tz) or []
    now_ms = time.time() * 1000
    real = [m for m in rows if not re.match(r"^\[(copy|test|draft)", m["subject"], re.I) and not MANUAL_RE.search(m["subject"])]   # our own copies are not Claude
    if any(any(k.lower() in m["subject"].lower() for k in MARK[kind]) and now_ms - m["time"] < 20 * 60000 for m in real):
        print("Claude is still sending – waiting 15 minutes before checking again")
        time.sleep(900)
        SENT_CACHE.pop(tz, None)

def already_in_sent(z, tz, kind, who):
    """True if an email of this kind for this person/branch is already in today's Sent folder."""
    wait_if_claude_busy(z, tz, kind)
    rows = sent_today(z, tz)
    if rows is None:
        return True          # cannot check -> safer to skip than to send twice
    for m in rows:
        sub = m["subject"]
        if re.match(r"^(re|fwd?):|^\[(copy|test)", sub, re.I) or MANUAL_RE.search(sub):   # a dashboard send never replaces the daily one
            continue
        if any(k.lower() in sub.lower() for k in MARK[kind]) and (not who or who.lower() in sub.lower()):
            return True
    return False

def logkey(key):
    """Public Actions log: never the person (the id is the last part of the key)."""
    p = key.split(":")
    if p[0] == "termination":
        p[0] = "staff"                       # private: the log never shows that a letter exists
    return ":".join(p[:-1]) if p[-1].isdigit() else ":".join(p)

def minify(h):
    return re.sub(r">[ \t]*\n\s*<", "><", h)

def send(z, cfg, key, to, subject, html, cc=None, args=None, tz="Asia/Kolkata", who=""):
    os.makedirs(OUT, exist_ok=True)
    fn = os.path.join(OUT, re.sub(r"[^\w.-]", "_", key) + ".html")
    open(fn, "w").write(html)
    if args and args.dry:
        print("DRY:", logkey(key)); return "dry"
    copy = bool(args and getattr(args, "copy", False))
    man = getattr(args, "manual", None)
    if man and not man.wants(key):
        return "skipped"                   # the dashboard asked for another email of this run
    if man and not copy:
        return man.send(z, cfg, key, to, subject, html, cc, tz, logkey(key))
    if copy:
        subject = "[COPY] " + subject
        banner = (f'<div style="background:#E8F1FF;padding:10px 12px;font:13px Arial;border-bottom:2px solid #2563EB">'
                  f'<b>COPY FOR MANNVEER – please forward</b><br>To: {to}' + (f'<br>CC: {cc}' if cc else '') + '</div>')
        html = re.sub(r"(<body[^>]*>)", r"\1" + banner, html, count=1) if "<body" in html else banner + html
        if S.already_sent("copy:" + key) and not args.force:
            print("Copy already sent today, skip:", logkey(key)); return "skipped"
        mid = z.send(cfg["test_to"], subject, minify(html), None)
        if man:
            man.done(); print("COPY SENT:", logkey(key)); return "copy"
        S.mark_sent("copy:" + key, {"to": cfg["test_to"], "subject": subject, "messageId": mid, "at": datetime.utcnow().isoformat()})
        print("COPY SENT:", logkey(key), mid); return "copy"
    if cfg["test_mode"]:
        key = "test:" + key        # a [TEST] send never blocks the real send of the same email (14 Dec 2026)
    if S.already_sent(key) and not (args and args.force):
        print("Already sent by this worker, skip:", logkey(key)); return "skipped"
    if not (args and args.force) and already_in_sent(z, tz, key.replace("test:", "", 1).split(":")[0], who):
        print("Claude already sent it today, skip:", logkey(key)); return "skipped"
    if cfg["test_mode"]:
        subject = "[TEST] " + subject
        banner = f'<div style="background:#FFF4E5;padding:8px;font:12px Arial">TEST MODE – real To: {to}' + (f' · CC: {cc}' if cc else '') + '</div>'
        html = re.sub(r"(<body[^>]*>)", r"\1" + banner, html, count=1) if "<body" in html else banner + html
        to, cc = cfg["test_to"], None
    mid = z.send(to, subject, minify(html), cc)
    S.mark_sent(key, {"to": to, "cc": cc, "subject": subject, "messageId": mid, "at": datetime.utcnow().isoformat()})
    log_to_dashboard(key, to, cc, subject, html, mid, cfg["test_mode"])
    print("SENT:", logkey(key), mid)
    return "test" if cfg["test_mode"] else "sent"      # only a real send may change warning levels / 3 PM log

def draft_to_mannveer(z, cfg, key, to, cc, subject, html, args, tz, who):
    """Warning level 3+ (runbook 0.5): never sent to the employee. If no email went out for this person today,
    send it ONLY to Mannveer, marked DRAFT, so he can approve and forward it himself."""
    if args and args.dry:
        return send(z, cfg, key, to, subject, html, cc, args, tz, who)
    if getattr(args, "manual", None):       # dashboard "Send": level 3+ still goes only to Mannveer
        return args.manual.draft(z, cfg, key, to, cc, subject, html, tz, logkey(key))
    if cfg["test_mode"]:
        key = "test:" + key
    if S.already_sent(key + ":draft") and not (args and args.force):
        print("Already sent by this worker, skip:", logkey(key)); return "skipped"
    if not (args and args.force) and already_in_sent(z, tz, key.replace("test:", "", 1).split(":")[0], who):
        print("Already in Sent folder, skip:", logkey(key)); return "skipped"
    banner = (f'<div style="background:#FDE2E3;padding:10px 12px;font:13px Arial;border-bottom:2px solid #C8102E">'
              f'<b>DRAFT – NOT SENT. Warning level 3 or higher needs management approval.</b><br>Would go to: {to}'
              + (f' · CC: {cc}' if cc else '') + '</div>')
    html = re.sub(r"(<body[^>]*>)", r"\1" + banner, html, count=1)
    mid = z.send(cfg["test_to"], ("[TEST] " if cfg["test_mode"] else "") + "[DRAFT – NOT SENT] " + subject, minify(html), None)
    S.mark_sent(key + ":draft", {"to": cfg["test_to"], "subject": subject, "messageId": mid, "at": datetime.utcnow().isoformat()})
    print("SENT:", logkey(key), mid)      # the log does not show who is at level 3+
    return "test" if cfg["test_mode"] else "sent"

def overdue_items(f, tz):
    """Overdue tasks + overdue scheduled calls for the staff email, oldest first, with days late (local date)."""
    today = datetime.now(ZoneInfo(tz)).date()
    out = []
    for t in f["open_tasks"]:
        due = t.get("Due_Date") or ""
        out.append({"subject": t.get("Subject") or "Task", "due": due, "module": "Tasks", "id": t["id"],
                    "days": (today - datetime.strptime(due, "%Y-%m-%d").date()).days if due else ""})
    for c in f["open_calls"]:
        st = (c.get("Call_Start_Time") or "")[:10]
        out.append({"subject": "Call – " + ((c.get("What_Id") or {}).get("name") or "scheduled call"), "due": st, "module": "Calls", "id": c["id"],
                    "days": (today - datetime.strptime(st, "%Y-%m-%d").date()).days if st else ""})
    return sorted(out, key=lambda x: x["due"] or "9")

def label(day):
    return datetime.strptime(day, "%Y-%m-%d").strftime("%A, %d %b %Y")

def hm(dt):
    return dt.strftime("%I:%M %p").lstrip("0")

def minutes(dts, tz):
    z = ZoneInfo(tz)
    return [d.astimezone(z).hour * 60 + d.astimezone(z).minute for d in dts]

def is_holiday_today(cfg, office):
    o = cfg["offices"][office]
    now = datetime.now(ZoneInfo(o["tz"]))
    return now.weekday() == 6 or now.date().isoformat() in o.get("holidays", [])

# ------------------------------------------------------------------ CHARTS / GOALS
def working_days_back(cfg, office, day, n):
    """The report day and the n-1 working days before it (Mon–Sat, skip holidays), oldest first."""
    hol = set(cfg["offices"][office].get("holidays", []))
    d = datetime.strptime(day, "%Y-%m-%d").date(); out = []
    while len(out) < n:
        if d.weekday() != 6 and d.isoformat() not in hol:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]

def personal_goal(cfg, u, users):
    """Mannveer's personal target, else the branch remainder shared by the other counselors (OTC only if listed)."""
    pt = {str(k): v for k, v in (cfg.get("personal_targets") or {}).items()}
    if u["id"] in pt:
        return pt[u["id"]]
    if "otc" in u["role"].lower():
        return 0
    br = [x for x in users if x["branch"] == u["branch"]]
    tgt = cfg["branch_managers"][u["branch"]]["target"]
    rest = [x for x in br if x["id"] not in pt and "otc" not in x["role"].lower()]
    left = max(0, tgt - sum(pt[x["id"]] for x in br if x["id"] in pt))
    return math.ceil(left / max(1, len(rest)))

def charts_and_goals(z, cfg, office, day, users):
    """Per user: last 6 working days {day, date, leads, calls, retained}, month-to-date retained, goal,
    working days left and retained needed per day. Read-only queries."""
    o = cfg["offices"][office]; tz = ZoneInfo(o["tz"])
    days = working_days_back(cfg, office, day, 6)
    dd = datetime.strptime(day, "%Y-%m-%d").date()
    first = dd.replace(day=1)
    last = dd.replace(day=calendar.monthrange(dd.year, dd.month)[1])
    hol = set(o.get("holidays", []))
    days_left = sum(1 for i in range(1, (last - dd).days + 1)
                    if (dd + timedelta(i)).weekday() != 6 and (dd + timedelta(i)).isoformat() not in hol)
    dl = {u["id"]: T.deadline_for(cfg, u["id"], day) for u in users}   # deadline targets (dashboard Targets tab)
    lo = min([days[0], first] + [min(dd, datetime.strptime(r["start"], "%Y-%m-%d").date()) for r in dl.values() if r])
    deals = z.coql(f"select Counselor_Owner, Date_Confirmation from Deals where (Date_Confirmation between '{lo}' and '{day}' and Initial_Payment_Confirmation = 'Yes')")
    a = D.iso(datetime.combine(days[0], dtime(0), tz)); b = D.iso(datetime.combine(days[-1], dtime(23, 59, 59), tz))
    conv = D.converted_leads(z, a, b)
    out = {}
    for u in users:
        calls = z.coql(f"select Call_Start_Time, Call_Duration, Call_Type, Outgoing_Call_Status from Calls where (Owner = '{u['id']}' and Call_Start_Time between '{a}' and '{b}')")
        leads = z.coql(f"select Created_Time from Leads where (Owner = '{u['id']}' and Created_Time between '{a}' and '{b}')")
        made, got = {}, {}
        for c in calls:
            if c.get("Call_Duration") and c.get("Call_Type") != "Missed" and c.get("Outgoing_Call_Status") != "Cancelled":
                k = D.P(c["Call_Start_Time"]).astimezone(tz).date(); made[k] = made.get(k, 0) + 1
        for l in leads + [x for x in conv if (x.get("Owner") or {}).get("id") == u["id"]]:
            k = D.P(l["Created_Time"]).astimezone(tz).date(); got[k] = got.get(k, 0) + 1
        mine = [x for x in deals if (x.get("Counselor_Owner") or {}).get("id") == u["id"]]
        trend = [{"day": d.strftime("%a"), "date": d.strftime("%d %b"), "leads": got.get(d, 0), "calls": made.get(d, 0),
                  "retained": sum(1 for x in mine if x["Date_Confirmation"] == d.isoformat())} for d in days]
        mtd = sum(1 for x in mine if x["Date_Confirmation"] >= first.isoformat())
        goal = personal_goal(cfg, u, users)
        need = max(0, goal - mtd)
        r_ = dl.get(u["id"])
        deadline = None
        if r_:
            dtg, dt_start = r_["target"], datetime.strptime(r_["start"], "%Y-%m-%d").date()
            dt_end = datetime.strptime(r_["end"], "%Y-%m-%d").date()
            done = sum(1 for x in mine if dt_start.isoformat() <= x["Date_Confirmation"] <= dd.isoformat())
            left = sum(1 for i in range(1, (dt_end - dd).days + 1)
                       if (dd + timedelta(i)).weekday() != 6 and (dd + timedelta(i)).isoformat() not in hol)
            need_d = max(0, dtg - done)
            deadline = {"target": dtg, "done": done, "deadline_label": f"{dt_end.day} {dt_end.strftime('%B')} {dt_end.year}",
                        "days_left": left, "need": need_d, "per_day": math.ceil(need_d / left) if left and need_d else need_d,
                        "final": dd >= dt_end}
        out[u["id"]] = {"deadline": deadline, "trend": trend, "mtd": mtd, "goal": goal, "target": cfg["branch_managers"][u["branch"]]["target"],
                        "days_left": days_left, "per_day": (math.ceil(need / days_left) if days_left and need else 0), "need": need}
    return out

# ------------------------------------------------------------------ STAFF + BRANCH
def zero_call_line(f):
    """'Things that are not correct': calls logged with 0:00 duration (as Claude writes it)."""
    n = len(f["made"]); zc = sum(1 for c in f["made"] if not re.search(r"[1-9]", str(c.get("Call_Duration") or "")))
    if not zc:
        return []
    return [(f"All {n} calls logged show 0:00 duration" if n > 1 else "Your call shows 0:00 duration") + " – please log real calls with the actual duration."] if zc == n \
        else [f"{zc} of your {n} calls show 0:00 duration – please log the actual duration."]

def run_staff(args, cfg, z):
    """Normal day: everybody. RESULT DAY (runbook 12.9, settings result_day): the other branches as usual; the result
    branch only gets the manager notice in the morning and all its emails at the result time (settings send_at, 12:00 PM on 21 Dec 2026)."""
    office = args.office
    if args.manual:                     # dashboard button: any time; the result-day branch keeps its own fixed time
        h = RD.hold(cfg, office)
        return staff_pass(args, cfg, z, skip_branch=h["branch"] if h else None)
    if not args.day and is_holiday_today(cfg, office):
        print("Holiday / Sunday – nothing sent"); return
    h = RD.hold(cfg, office)
    if not h or (args.day and not args.phase):
        if args.result_only:
            print("No result day today – nothing to do"); return
        return staff_pass(args, cfg, z)
    ph, br = RD.phase(cfg, h, args.phase), h["branch"]
    print(f"Result day for {br}: phase {ph}")
    real = not (args.dry or args.copy or cfg["test_mode"])
    err = None
    if not args.result_only and not args.phase:
        try:
            staff_pass(args, cfg, z, skip_branch=br)
        except (Exception, SystemExit) as e:      # never lose the result emails because of another branch
            err = e; print("::warning::Other branches failed:", type(e).__name__)
    if ph == "morning":
        if not args.result_only:
            result_notice(args, cfg, z, h)
    elif args.copy and not args.phase:
        print("Result emails are not copied")
    else:
        if real:
            RD.wait_until(RD.send_at(cfg, h) - timedelta(minutes=RD.PREPARE_MIN), "reading fresh data at")
        SENT_CACHE.clear(); DL._REQ.clear(); D._RETAINED = None
        cfg["_result_until"] = h["date"]
        cfg["_hold_send"] = RD.send_at(cfg, h) if real else None
        staff_pass(args, cfg, z, only_branch=br, result=h)
    if err:
        raise err

def result_notice(args, cfg, z, h):
    """9:30 AM on the result day: only the branch manager – pending work until payments_until, result at send_at, who stands where."""
    office = h.get("office", "india"); br = h["branch"]
    day = D.report_day(cfg, office)
    users = [u for u in D.staff(z, cfg, office) if u["branch"] == br]
    cfg["_result_until"] = h["date"]
    DR = deadline_results(z, cfg, office, day, users)
    rows, dl = [], ""
    for u in users:
        fr = (DR.get(u["id"]) or {}).get("final")
        if fr:
            dl = fr["deadline_label"]
            rows.append({"name": u["full_name"], "target": fr["target"], "done": fr["done"], "waiting": len(fr["requests"])})
    cfg["_result_until"] = None
    if not rows:
        raise RuntimeError("Result day is set, but no target ended – check settings result_day and the dashboard Targets tab")
    names = {u["id"]: u["full_name"] for u in users}
    since = datetime.strptime(day, "%Y-%m-%d").date() - timedelta(days=60)
    reqs = [{"name": x.get("Deal_Name") or "Deal", "id": x["id"], "status": x.get("Initial_Payment_Confirmation") or "Not checked yet",
             "who": names[(x.get("Counselor_Owner") or {}).get("id")]} for x in DL.payment_requests(z, cfg, office, since)
            if (x.get("Counselor_Owner") or {}).get("id") in names]
    m = cfg["branch_managers"][br]; name = br.replace("_", " ").title()
    html = RE.notice_email({"manager": m["first"], "branch": name, "date_label": label(h["date"]), "until": h["payments_until"],
                            "at": datetime.strptime(h["send_at"], "%H:%M").strftime("%I:%M %p").lstrip("0"), "deadline_label": dl, "rows": rows, "requests": reqs})
    send(z, cfg, f"notice:{br}:{h['date']}", m["to"], f"Result Day Notice – {name} – {label(h['date'])}", html, None, args,
         cfg["offices"][office]["tz"], name)

def staff_pass(args, cfg, z, only_branch=None, skip_branch=None, result=None):
    office = args.office
    o = cfg["offices"][office]; tz = o["tz"]
    day = args.day or D.report_day(cfg, office)
    T.use_day(cfg, day)
    users = [u for u in D.staff(z, cfg, office) if u["branch"] != skip_branch and only_branch in (None, u["branch"])]
    att = D.attendance(z, cfg, day, users)
    attd = D.attendance_detail(z, cfg, day, users)
    dates = D.staff_dates(S)
    send_date = datetime.now(ZoneInfo(tz)).date().isoformat()
    facts = D.collect(z, cfg, office, day, users)
    if not users or sum(len(f["leads"]) for f in facts.values()) == 0:
        raise SystemExit("CRM data looks empty – nothing sent")
    try:
        cg = charts_and_goals(z, cfg, office, day, users)
    except Exception as e:
        print("Charts skipped:", e); cg = {}
    DR = deadline_results(z, cfg, office, day, users, cg)
    sign = D.sign_times(z, cfg, office, day, users)
    strike = S.load("strike_log.json", {})
    users = [u for u in users if not (strike.get(u["id"]) or {}).get("terminated")
             or (result and S.already_sent(f'termination:{office}:{day}:{u["id"]}'))]      # no daily emails after a termination notice
    months = add_month(z, cfg, office, users, DR) if any(v.get("final") for v in DR.values()) else {}
    if result:
        DR = result_snapshot(args, cfg, DR)
    log3 = S.load("three_pm_log.json", {}).get(day, {}).get(office)
    occasion = cfg.get("occasions", {}).get(datetime.now(ZoneInfo(tz)).date().isoformat())
    a, b = D.day_window(tz, day)
    results, wfacts, carry_absent = {}, [], {}
    for u in users:
        uid, f = u["id"], facts[u["id"]]
        present = att.get(uid) in ("Present", "Not found", "Unknown")
        logged = set(log3[uid]) if log3 and uid in log3 else None    # not logged -> rebuild (runbook 4b)
        misses = R.serious_misses(cfg, office, day, f, logged, set(o.get("holidays", [])))
        new_state, status, lab, note = R.decide(cfg, uid, day, strike.get(uid), misses, present)
        fr = (DR.get(uid) or {}).get("final")
        carry = (strike.get(uid) or {}).get("deadline_carry")
        if not fr and carry and present and carry.get("end", "") >= (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=21)).date().isoformat():
            fr = carry                    # result of a deadline that ended while this person was absent (runbook 12.8)
            DR.setdefault(uid, {"final": None, "next": None})["final"] = fr
            print("Deadline result carried to a later email (person was absent on result day)")
        if fr and present:
            new_state.pop("deadline_carry", None)
            status, lab, note = deadline_warning(cfg, uid, day, new_state, status, lab, note, fr, (strike.get(uid) or {}).get("level", 0))
        elif fr and not present:
            carry_absent[uid] = fr      # absent / on leave: result still goes out today in its own email (Mannveer, 21 Dec 2026)
        pend = [l for l in f["leads"] if l["first_touch"] is None]
        late = [l for l in f["leads"] if l["first_touch"] and a <= l["first_touch"] <= b and (l["first_touch"] - l["created"]).total_seconds() > 86400]
        results[uid] = dict(user=u, f=f, misses=misses, state=new_state, status=status, label=lab, note=note,
                            present=present, pending=pend, late=late)
        if present:
            wfacts.append({"user_id": uid, "first_name": u["first_name"], "date_label": label(day), "status": status,
                           "warning_note": note, "occasion": occasion, "attendance": att.get(uid),
                           "calls_made": len(f["made"]), "notes": len(f["notes"]), "leads_assigned": len(f["leads_in"]),
                           "retained": len(f["retained"]), "converted": len(f["deals"]), "pending_leads": len(pend),
                           "late_leads": len(late), "serious_misses": len(misses),
                           "leads_created": len(f["leads_new"]), "calls_scheduled": len(f["sched"]),
                           "overdue_items": len(f["open_tasks"]) + len(f["open_calls"]),
                           "check_in": (attd.get(uid) or {}).get("first_in"), "check_out": (attd.get(uid) or {}).get("last_out"),
                           "late_by": (attd.get(uid) or {}).get("late_by"),
                           "mood": EE.pick_mood({"kpis": {"calls_made": len(f["made"]), "notes": len(f["notes"]), "calls_scheduled": len(f["sched"])},
                                                 "warning_level": new_state.get("level", 0) if status.startswith("w") else 0,
                                                 "status": "ok" if status in ("ok", "relief") and not pend else ("rem" if status in ("rem", "new", "relief", "ok") else "warn"),
                                                 "grace": status == "new"}),
                           "clean_days": new_state.get("clean_days", 0),
                           "zero_calls": sum(1 for c in f["made"] if not re.search(r"[1-9]", str(c.get("Call_Duration") or ""))),
                           "deadline": writer_deadline(fr) or (cg.get(uid) or {}).get("deadline"),
                           "next_target": {k: v for k, v in ((DR.get(uid) or {}).get("next") or {}).items() if k in ("target", "deadline_label", "per_day", "days_left", "new")} or None,
                           "mtd": (cg.get(uid) or {}).get("mtd", 0),
                           "goal": (cg.get(uid) or {}).get("goal")})   # no client / lead names are sent to the AI
    texts = W.write(cfg, wfacts)
    if result:
        present_again(z, cfg, office, day, results, carry_absent, strike, result)
    terms = plan_terminations(z, cfg, office, users, results, DR, months, result)
    hist = S.load("strike_history.json", [])
    changed = False
    if cfg.get("_hold_send"):
        RD.wait_until(cfg["_hold_send"], "result emails go out at")
    for uid, r in results.items():
        u, f = r["user"], r["f"]
        if not r["present"]:
            if uid in carry_absent:
                print("Absent on report day – target result goes out in a separate email now")
                if not args.dry and not getattr(args, "copy", False) and not cfg["test_mode"] and not args.manual:
                    strike.setdefault(uid, dict(r["state"]))["deadline_carry"] = carry_absent[uid]; changed = True   # kept if the send fails
            else:
                print("Absent on report day – no email")
                hist.append({"day": day, "user": u["full_name"], "result": "absent – no email"})
            continue
        if uid in terms:
            what = send_termination(args, cfg, z, office, day, u, terms[uid], tz)
            if what == "sent":
                r["state"]["terminated"] = terms[uid]["result"]["end"] if terms[uid]["sent"] else None
                strike[uid] = r["state"]; changed = True
                hist.append({"day": day, "user": u["full_name"], "result": "TERMINATED – WARNING 4 (letter " + ("sent" if terms[uid]["sent"] else "waiting for management approval") + ")", "misses": []})
            continue
        t = texts[uid]
        lvl = r["state"]["level"]
        st = "ok" if r["status"] in ("ok", "relief") and not r["pending"] else ("rem" if r["status"] in ("rem", "new", "relief", "ok") else "warn")
        intro = t["intro"]
        if r["status"] == "relief":
            intro = f'<div style="background:#EEFAF2;border-left:4px solid #15803D;padding:10px;margin-bottom:8px">{r["note"]}</div>' + intro
        stext = {"new": "NEW – training period, no warnings", "rem": r["note"] or "First serious miss – this is a reminder only.",
                 "relief": "Relief today – no warning."}.get(r["status"], r["note"] or "")
        if r["misses"]:
            stext += "<br>" + "<br>".join(f'• <a href="{EX.url(m["module"], m["id"])}">{m["name"]}</a> – {m["detail"]}' for m in r["misses"][:10])
        ev = f["crm_events"]
        d = {"user_id": uid, "full_name": u["full_name"], "first_name": u["first_name"], "date_label": label(day),
             "kpis": {"leads_assigned": len(f["leads_in"]), "calls_made": len(f["made"]), "calls_scheduled": len(f["sched"]),
                      "notes": len(f["notes"]), "overdue": len(f["open_tasks"]) + len(f["open_calls"]),
                      "leads_created": len(f["leads_new"]), "tasks_created": len(f["tasks_created"]),
                      "converted": len(f["deals"]), "retained": len(f["retained"]), "crm_actions": len(ev)},
             # the CURRENT level is always shown (Mannveer 14 Dec: a clean day does not hide an existing warning)
             "warning_level": lvl, "mood_level": lvl if r["status"].startswith("w") else 0,
             "status": st, "intro": intro, "status_text": stext,
             "clean_days": r["state"].get("clean_days", 0), "clean_reset": cfg["rules"]["clean_days_reset"],
             "time": {"tz": o["tz_label"], "apps": [
                 {"name": "CRM", "minutes": minutes(ev, tz), "detail": ", ".join(f"{v} {k}" for k, v in f["breakdown"].items() if v)},
                 {"name": "Sign", "minutes": minutes(sign.get(uid, []), tz), "detail": "Agreements sent for signing"}]},
             "done": t["done"],
             "incorrect": [f'{l["name"]} was contacted late ({hm(l["first_touch"])}, more than 24 hours after it arrived).' for l in r["late"][:5]]
                          + zero_call_line(f)
                          + [x for x in t.get("incorrect", []) if not re.search(r"0:00|duration", x, re.I)][:3],
             "pending": [{"name": l["name"], "source": l["source"], "arrived": l["created"].strftime("%d %b %I:%M %p"), "id": l["id"]}
                         for l in sorted(r["pending"], key=lambda x: x["created"])],
             "pending_cap": 15,
             "overdue_items": overdue_items(f, tz)[:10]}
        ad = attd.get(uid)
        if ad:
            d["attendance"] = ad
        g = cg.get(uid) or {}
        if g.get("deadline"):
            d["deadline_target"] = g["deadline"]
        fr = (DR.get(uid) or {}).get("final")
        if fr:
            d["deadline_result"] = fr
            d["manager_first"] = cfg["branch_managers"][u["branch"]]["first"]
            d["deadline_warning"] = fr.get("warning")
        if g:
            d["trend"] = g["trend"]
            d["progress"] = {"my_mtd": g["mtd"], "target": g["target"], "branch": u["branch"].replace("_", " ").title(),
                             **({"my_goal": g["goal"], "need": g["need"], "days_left": g["days_left"], "per_day": g["per_day"]} if g.get("goal") else {})}
        if not f["retained"] and not fr and (g.get("goal") or "otc" not in u["role"].lower()):
            d["justify"] = {"leads_assigned": len(f["leads_in"]), "leads_created": len(f["leads_new"]), "calls": len(f["made"]),
                            "mtd": g.get("mtd", 0), "goal": g.get("goal", 0), "closest": []}
        sd = dates.get(u["email"]) or {}
        d.update(send_date=send_date, birthday=sd.get("birthday"), joined=sd.get("joined"))
        d["tips"] = t["tips"] + ([] if any("24 hours" in x for x in t["tips"]) else ["Please contact every lead created or assigned to you within 24 hours."])
        if t.get("signoff"):
            d["signoff"] = t["signoff"]
        else:
            d["signoff"] = W.signoff(EE.pick_mood(d), u["first_name"], bool(r["misses"] or r["pending"] or d["overdue_items"]))
        html = EE.staff_email(d)
        # Zoho Mail rejects bodies around 60 KB (MORE_THAN_MAX_LENGTH, runbook 5.7). Shrink the long lists first;
        # only if it is still too big, leave out the 6-day chart. The heading still shows the full pending count.
        for pc, oc in ((10, 10), (5, 5), (3, 3)):
            if len(minify(html)) <= 50000:
                break
            d["pending_cap"] = pc; d["overdue_items"] = d["overdue_items"][:oc]
            html = EE.staff_email(d)
        if len(minify(html)) > 56000 and d.get("trend"):
            d.pop("trend"); html = EE.staff_email(d); print("Large email – 6-day chart left out")
        print(f"Email size {len(minify(html)) // 1024} KB")
        prefix = f'⚠️ {r["label"]} – ' if r["status"].startswith("w") else ""
        if fr and fr["cat"] == "achieved" and not prefix:
            prefix = "🏆 Target achieved – "
        cc = cfg["ludhiana_staff_cc"] if u["branch"] == "ludhiana" else None
        subj = f'{prefix}Daily CRM Report – {u["full_name"]} – {label(day)}'
        if lvl >= 3 and r["status"].startswith("w") and not getattr(args, "copy", False) and not w3_approved(cfg, lvl, fr):
            # Runbook 0.5: level 3+ is NEVER sent to the employee (only exception: w3_approved). Mannveer gets it to approve / forward himself.
            what = draft_to_mannveer(z, cfg, f"staff:{office}:{day}:{uid}", u["email"], cc, subj, html, args, tz, u["full_name"])
        else:
            what = send(z, cfg, f"staff:{office}:{day}:{uid}", u["email"], subj, html, cc, args, tz, u["full_name"])
        # Save the warning level only when THIS run sent the email. If Claude already sent it, Claude owns the level.
        if what == "sent":
            strike[uid] = r["state"]; changed = True
            hist.append({"day": day, "user": u["full_name"], "result": r["label"], "misses": [m["id"] for m in r["misses"]]})
    if changed:
        S.save("strike_log.json", strike); S.save("strike_history.json", hist[-3000:])
    # Before the branch report, so the manager sees the absent people's result and warning too.
    try:
        if not args.manual:
            send_carried_results(args, cfg, z, office, users, strike, carry_absent)
    except Exception as e:
        print("::warning::Target results for absent people skipped:", type(e).__name__, str(e)[:200])
    run_branch(args, cfg, z, office, day, results, att, attd, cg, DR, terms)

# ------------------------------------------------------------------ RESULT DAY helpers (runbook 12.9, result_day.py)
def add_month(z, cfg, office, users, DR):
    """Leads of the month (received / cold / clients / pending) for everybody with a result. Never stops the emails."""
    us = [u for u in users if (DR.get(u["id"]) or {}).get("final")]
    try:
        m = RD.lead_month(z, cfg, office, us)
    except Exception as e:
        print("::warning::Month lead numbers skipped:", type(e).__name__, str(e)[:150]); return {}
    for u in us:
        DR[u["id"]]["final"]["month"] = m.get(u["id"])
    print("Leads this month (team): " + ", ".join(f"{k} {sum(v[k] for v in m.values())}" for k in ("received", "cold", "clients", "pending")))
    return m

SNAP = "deadline_results.json"

def result_snapshot(args, cfg, DR):
    """The result announced at the result time is final: save it once, and use the saved one in every later run of the day
    (safety re-check, boss report), so nobody's result changes after it was sent. Tests and dry runs never save."""
    snap = S.load(SNAP, {})
    for v in DR.values():
        fr = v.get("final")
        if fr:
            apply_snapshot(v, snap)
    if not (args.dry or args.copy or cfg["test_mode"]):
        for uid, v in DR.items():
            if v.get("final"):
                snap.setdefault(v["final"]["end"], {}).setdefault(uid, {k: x for k, x in v["final"].items() if k != "warning"})
        S.save(SNAP, {k: snap[k] for k in sorted(snap)[-6:]})
    return DR

def apply_snapshot(v, snap, uid=None):
    fr = v["final"]
    old = (snap.get(fr["end"]) or {}).get(uid or fr.get("uid"))
    if old:
        fr.update(old)

def present_again(z, cfg, office, day, results, carry_absent, strike, result):
    """Absent / on leave on the report day and the missed target brings Warning 4: the termination step runs today all the same
    (Mannveer, 21 Dec 2026: on a result day everybody gets their result). The letter itself still needs approval (RD.may_terminate).
    Everybody else who was absent gets the separate 'Retainment Target Result' email now – send_carried_results."""
    for uid in [uid for uid, fr in carry_absent.items() if fr["cat"] == "missed" and (strike.get(uid) or {}).get("level", 0) >= 3]:
        r, fr = results[uid], json.loads(json.dumps(carry_absent[uid]))
        st = json.loads(json.dumps(r["state"]))
        s_, l_, n_ = deadline_warning(cfg, uid, day, st, "ok", "", "", fr, (strike.get(uid) or {}).get("level", 0))
        if st.get("level", 0) >= 4 and s_.startswith("w"):
            carry_absent[uid].update(fr); carry_absent.pop(uid)
            r["state"], r["status"], r["label"], r["note"], r["present"] = st, s_, l_, n_, True

def plan_terminations(z, cfg, office, users, results, DR, months, result):
    """Warning 4 because of a missed target on the result day -> termination letter instead of the daily email.
    Sent to the employee only when Mannveer approved exactly this person (RD.may_terminate); otherwise a draft to him."""
    out = {}
    if not result:
        return out
    due = [uid for uid, r in results.items() if r["present"] and r["state"].get("level", 0) >= 4
           and ((DR.get(uid) or {}).get("final") or {}).get("cat") == "missed" and r["status"].startswith("w")]
    if not due:
        return out
    fr0 = DR[due[0]]["final"]
    team = [u for u in users if (DR.get(u["id"]) or {}).get("final")]
    act = RD.activity(z, cfg, office, team, fr0["start"], fr0["end"])
    for uid in due:
        r, fr = results[uid], DR[uid]["final"]
        ok = RD.may_terminate(uid, fr)
        out[uid] = {"name": r["user"]["full_name"], "sent": ok, "result": fr, "month": months.get(uid),
                    "review": RD.review(act, uid, fr, months.get(uid), len(r["pending"]), len(r["f"]["open_tasks"]) + len(r["f"]["open_calls"]))}
        fr["warning"] = "FINAL WARNING"
    return out

def send_termination(args, cfg, z, office, day, u, t, tz):
    br = cfg["branch_managers"][u["branch"]]["first"]
    html = RE.termination_email({"full_name": u["full_name"], "first_name": u["first_name"], "manager": br, "branch": u["branch"].replace("_", " ").title(),
                                 "date_label": label(datetime.now(ZoneInfo(tz)).date().isoformat()), "result": t["result"], "month": t["month"], "review": t["review"]})
    print(f"Email size {len(minify(html)) // 1024} KB")
    cc = cfg["ludhiana_staff_cc"] if u["branch"] == "ludhiana" else None
    subj = f'Notice of Termination – {u["full_name"]} – Warning 4'
    key = f'termination:{office}:{day}:{u["id"]}'
    if t["sent"] and not getattr(args, "copy", False):
        return send(z, cfg, key, u["email"], subj, html, cc, args, tz, u["full_name"])
    return draft_to_mannveer(z, cfg, key, u["email"], cc, subj, html, args, tz, u["full_name"])

# ------------------------------------------------------------------ DEADLINE TARGETS (runbook 12.8)
def deadline_results(z, cfg, office, day, users, cg=None):
    """Result of a deadline that just ended + the running / new deadline target, per person (deadline.py).
    The running target replaces the one in charts_and_goals so the result day can also announce the new target."""
    try:
        DR = DL.results(z, cfg, office, day, users)
    except Exception as e:
        print("::warning::Deadline results skipped (query failed):", str(e)[:200]); return {}
    new = [v["next"] for v in DR.values() if (v.get("next") or {}).get("new")]
    if new:
        print(f"New targets announced: {len(new)} people")
    for uid, g in (cg or {}).items():
        g["deadline"] = (DR.get(uid) or {}).get("next")
    fin = [v["final"] for v in DR.values() if v.get("final")]
    if fin:   # public Actions log: totals only, never per person (AGENTS.md rule 6)
        print("Deadline result: " + ", ".join(f'{c} {sum(1 for f in fin if f["cat"] == c)}' for c in ("achieved", "pending", "missed")))
    return DR

def deadline_warning(cfg, uid, day, state, status, lab, note, fr, old_level=None):
    """A missed deadline target adds one warning level (Mannveer, 11 Dec 2026). Not for grace / paused people.
    ONE WARNING PER DAY (Mannveer, 11 Dec 2026): if the daily rules already raised the level today (old_level =
    level saved before this run), the missed target is recorded but does not add a second level."""
    if fr["cat"] == "achieved" and status != "new":
        old = DL.clear_warnings(state, fr)          # Mannveer, 21 Dec 2026: target achieved = all warnings removed
        if old:
            fr["cleared"] = old
            return "ok", "", ""
        return status, lab, note
    if fr["cat"] != "missed" or status in ("absent", "new") or R.paused(cfg, uid, day):
        return status, lab, note
    key = f'{fr["start"]}..{fr["end"]}'
    if old_level is not None and state.get("level", 0) > old_level and key not in (state.get("deadline_warned") or []):
        state.setdefault("deadline_warned", []).append(key)        # already warned today -> no second level
    lvl = DL.apply_warning(cfg, state, fr)
    if lvl is None:
        return status, lab, note
    fr["warning"] = R.LEVEL_TXT[lvl]
    why = f'Retainment target for {fr["deadline_label"]} not achieved ({fr["done"]} of {fr["target"]}) – {R.LEVEL_TXT[lvl]}.'
    return f"w{lvl}", R.LEVEL_TXT[lvl], why + (" " + note if note and status.startswith("w") else "")

def w3_approved(cfg, lvl, fr):
    """Mannveer approved (21 Dec 2026, settings warning3_approved): a Warning 3 that comes from a missed deadline target
    listed there is SENT to the person (CC branch manager) instead of a draft. Every other level 3+ email stays a draft (rule 0.5)."""
    return (lvl == 3 and bool(fr) and fr.get("cat") == "missed" and bool(fr.get("warning"))
            and str(fr.get("end")) in {str(x) for x in (cfg.get("warning3_approved") or [])})

def warn_label(w):
    """Level 3+ is only a draft for Mannveer (runbook 0.5) – never call it 'issued' to managers."""
    if w and w not in ("WARNING 1", "WARNING 2", "TERMINATION NOTICE SENT"):
        return f"{w} – waiting for management approval"
    return w

def send_carried_results(args, cfg, z, office, users, strike, extra=None):
    """Someone absent / on leave on the report day of a target result: they get a separate 'Retainment Target Result' email
    with the result and the warning in the SAME run as everybody else (Mannveer, 21 Dec 2026 – before: only after check-in).
    A result kept in strike_log (deadline_carry) because a send failed goes out in the next run."""
    tz = cfg["offices"][office]["tz"]
    today = datetime.now(ZoneInfo(tz)).date().isoformat()
    due = {u["id"]: (strike.get(u["id"]) or {}).get("deadline_carry") or (extra or {}).get(u["id"]) for u in users}
    due = {k: v for k, v in due.items() if v}
    if not due:
        return
    us = [u for u in users if u["id"] in due]
    nxt = deadline_results(z, cfg, office, D.report_day(cfg, office), us)
    changed = False
    for u in us:
        uid = u["id"]
        st = json.loads(json.dumps(strike.get(uid) or {"level": 0}))
        fr = due[uid]; st.pop("deadline_carry", None)
        if st.get("terminated"):
            continue
        old = st.get("level", 0)
        status, lab, note = deadline_warning(cfg, uid, today, st, "ok", "", "", fr, old)
        lvl = st.get("level", 0)
        br = cfg["branch_managers"][u["branch"]]["first"]
        body = (EE.section(f'<p style="margin:0 0 12px;">Dear <b>{HT.escape(u["first_name"])}</b>,</p><p style="margin:0;">Here is the result of your '
                           f'retainment target for <b>{fr["deadline_label"]}</b>. You were not in the office on the report day, so your result '
                           f'comes to you in this separate email.</p>'
                           + EE.deadline_result_block(fr, u["first_name"], br, fr.get("warning"), 0)
                           + EE.deadline_block((nxt.get(uid) or {}).get("next")))
                + EE.section('<p style="margin:6px 0 22px;font-size:13px;">Kind regards,<br><b>Mannveer Singh</b><br>CRM Administration · Surrey Immigration Consultancy</p>'))
        html = EE.shell("Retainment Target Result", f'{HT.escape(u["full_name"])} · {fr["deadline_label"]}', body)
        subj = (f'⚠️ {lab} – ' if status.startswith("w") else "🏆 Target achieved – " if fr["cat"] == "achieved" else "") + f'Retainment Target Result – {fr["deadline_label"]} – {u["full_name"]}'
        cc = cfg["ludhiana_staff_cc"] if u["branch"] == "ludhiana" else None
        key = f'target:{office}:{fr["end"]}:{uid}'
        if lvl >= 3 and status.startswith("w") and not getattr(args, "copy", False) and not w3_approved(cfg, lvl, fr):
            what = draft_to_mannveer(z, cfg, key, u["email"], cc, subj, html, args, tz, u["full_name"])
        else:
            what = send(z, cfg, key, u["email"], subj, html, cc, args, tz, u["full_name"])
        if what == "sent":
            strike[uid] = st; changed = True
    if changed:
        S.save("strike_log.json", strike)

def writer_deadline(fr):
    if not fr:
        return None
    return {"final": True, "result": {"missed": "not_achieved"}.get(fr["cat"], fr["cat"]), "done": fr["done"], "target": fr["target"],
            "deadline_label": fr["deadline_label"], "waiting_confirmation": len(fr["requests"])}

def branch_final(cfg, rs, DR, manager, pend_by_uid=None):
    """Data for the branch manager 'final result' section (email_engine_extra.deadline_final_section)."""
    rows, reqs = [], []
    for r in rs:
        fr = (DR.get(r["user"]["id"]) or {}).get("final")
        if not fr:
            continue
        ask = []
        if fr.get("team_calls_per_day") is not None and fr["calls_per_day"] < fr["team_calls_per_day"]:
            ask.append("why so few calls per day")
        if fr.get("zero_days") and fr["zero_days"] >= max(1, fr["work_days"] // 2):
            ask.append("which clients were close to paying and what stopped them")
        if fr.get("conv") is not None and fr.get("team_conv") is not None and fr["conv"] < fr["team_conv"]:
            ask.append("how leads are followed up after the first call")
        if r["pending"]:
            n = len(r["pending"]); ask.append(f'{n} lead{"s" if n != 1 else ""} still without a call or note')
        if fr["requests"]:
            ask.append(f'{len(fr["requests"])} payment request(s) waiting for accounts')
        rows.append({"name": r["user"]["full_name"], **{k: fr[k] for k in ("target", "done", "short", "cat", "leads", "calls", "calls_per_day",
                     "conv", "team_conv", "zero_days", "work_days")}, "requests": len(fr["requests"]),
                     "warning": fr["warning"] if w3_approved(cfg, 3, fr) and fr.get("warning") == "WARNING 3" else warn_label(fr.get("warning")), "month": fr.get("month"), "cleared": fr.get("cleared", 0),
                     "ask": "; ".join(ask[:3])})
        reqs += [dict(x, who=r["user"]["full_name"]) for x in fr["requests"]]
    if not rows:
        return None
    one = next(v["final"] for v in DR.values() if v.get("final"))
    order = {"missed": 0, "pending": 1, "achieved": 2}
    rows.sort(key=lambda x: (order[x["cat"]], x["done"] / max(1, x["target"])))
    return {"label": one["deadline_label"], "period": f'{one["start_label"]} – {one["deadline_label"]}',
            "team_target": sum(x["target"] for x in rows), "team_done": sum(x["done"] for x in rows), "rows": rows, "requests": reqs}

def branch_guide(df, nxt_rows, results_br, manager):
    """'How to reach the next target' for the branch manager – built only from this run's numbers."""
    g = []
    if nxt_rows:
        tt = sum(x["target"] for x in nxt_rows); dn = sum(x["done"] for x in nxt_rows)
        dl = nxt_rows[0].get("days_left", 0); lab = nxt_rows[0]["deadline_label"]
        per = math.ceil(max(0, tt - dn) / dl) if dl else max(0, tt - dn)
        g.append(f"<b>Team number:</b> {tt - dn} retained needed by {lab} in {dl} working days = <b>{per} per day</b> for the team. "
                 f"Start every morning with a 10-minute huddle: each person says their number for the day and the clients they will close.")
    if df and df.get("requests"):
        g.append(f"<b>Payments first:</b> {len(df['requests'])} clients already have Initial Payment Request ticked – get accounts to confirm them today. "
                 f"This is the fastest way to add retained clients.")
    ach = [r["name"].split()[0] for r in (df or {}).get("rows", []) if r["cat"] == "achieved"]
    miss = [r for r in (df or {}).get("rows", []) if r["cat"] == "missed"]
    if ach and miss:
        g.append(f"<b>Pair people up:</b> let {', '.join(ach[:3])} (achieved) sit with the people who missed for one hour this week and show how they follow up clients until payment.")
    pend = sum(len(r["pending"]) for r in results_br)
    if pend:
        g.append(f"<b>No lead left behind:</b> the team has {pend} leads with no call or note – make sure every one is called before 1 PM today.")
    zero = [r for r in miss if r["zero_days"] >= max(1, r["work_days"] // 2)]
    if zero:
        g.append(f"<b>Daily check at 5 PM:</b> ask who has retained 0 today – {', '.join(r['name'].split()[0] for r in zero[:4])} had most days with 0 retained in the last target.")
    g.append("<b>Check retained every evening</b> against each person's daily number and help the same day when someone is behind – do not wait for the deadline.")
    return g

def run_branch(args, cfg, z, office, day, results, att, attd=None, cg=None, DR=None, terms=None):
    attd = attd or {}; cg = cg or {}; DR = DR or {}
    o = cfg["offices"][office]
    dd = datetime.strptime(day, "%Y-%m-%d").date()
    first = dd.replace(day=1)
    deals = z.coql(f"select Deal_Name, Counselor_Owner, Date_Confirmation from Deals where (Date_Confirmation between '{first}' and '{day}' and Initial_Payment_Confirmation = 'Yes')")
    last = dd.replace(day=calendar.monthrange(dd.year, dd.month)[1])
    wd = lambda a, b: sum(1 for i in range((b - a).days + 1) if (a + timedelta(i)).weekday() != 6 and (a + timedelta(i)).isoformat() not in o.get("holidays", []))
    total, done_days = wd(first, last), wd(first, dd)
    left = max(0, total - done_days)
    now_d = datetime.now(ZoneInfo(o["tz"])).date()                      # WARNING RISK = same rule as the 3 PM reminder (runbook 8.4)
    lim_d = (now_d - timedelta(days=cfg["rules"]["overdue_days"])).isoformat()
    fol = D.followups(z, cfg, office, day, [r["user"] for r in results.values()]) if results else None
    for br in sorted({r["user"]["branch"] for r in results.values()}):
        m = cfg["branch_managers"][br]
        rs = [r for r in results.values() if r["user"]["branch"] == br]
        ids = {r["user"]["id"] for r in rs}
        former = D.former_members(z, cfg, office, br, ids)      # deactivated staff still count for the branch (23 Dec 2026)
        mine = [x for x in deals if (x.get("Counselor_Owner") or {}).get("id") in ids | set(former)]
        mtd = len(mine); dayr = sum(1 for x in mine if x["Date_Confirmation"] == day)
        former_mtd = [{"name": nm, "mtd": n} for k, nm in sorted(former.items(), key=lambda kv: kv[1])
                      if (n := sum(1 for x in mine if x["Counselor_Owner"]["id"] == k))]
        print(f"Branch {br}: {mtd} retained this month, {sum(x['mtd'] for x in former_mtd)} of them by {len(former_mtd)} former staff")
        need = math.ceil((m["target"] - mtd) / left) if left and mtd < m["target"] else 0
        rows, unc, ovl = [], [], []
        for r in rs:
            u, f = r["user"], r["f"]
            um = sum(1 for x in mine if x["Counselor_Owner"]["id"] == u["id"])
            st = "absent" if not r["present"] else ("new" if r["status"] == "new" else (r["status"] if r["status"].startswith("w") else ("top" if len(f["retained"]) >= 2 else "ok" if r["status"] in ("ok", "relief") else "rem")))
            if r["present"] and r["status"] != "new" and r["state"].get("level", 0) and not st.startswith("w"):
                st = f'w{min(r["state"]["level"], 4)}'     # existing warning stays visible on a clean day (14 Dec 2026)
            rows.append({"name": u["full_name"], "role": u["role"], "leads_in": len(f["leads_in"]), "contacted": len(f["leads_in"]) - sum(1 for l in r["pending"] if l["id"] in {x["id"] for x in f["leads_in"]}),
                         "calls": len(f["made"]), "notes": len(f["notes"]), "pending": len(r["pending"]), "overdue": len(f["open_tasks"]) + len(f["open_calls"]),
                         "converted": len(f["deals"]), "retained": len(f["retained"]), "mtd_retained": um, "status": st})
            unc += [{"name": l["name"], "detail": f'{u["first_name"]} · arrived {l["created"].strftime("%d %b")}', "module": "Leads", "id": l["id"], "risk": l["created"].astimezone(ZoneInfo(o["tz"])).date() < now_d} for l in r["pending"]]
            ovl += [{"name": t.get("Subject") or "Task", "detail": f'{u["first_name"]} · due {t.get("Due_Date")}', "module": "Tasks", "id": t["id"], "risk": (t.get("Due_Date") or "9") <= lim_d} for t in f["open_tasks"]]
            ovl += [{"name": (c.get("What_Id") or {}).get("name") or "Call", "detail": f'{u["first_name"]} · call planned {(c.get("Call_Start_Time") or "")[:10]}', "module": "Calls", "id": c["id"], "risk": (c.get("Call_Start_Time") or "9")[:10] <= lim_d} for c in f["open_calls"]]
        team = {k: sum(x[k] for x in rows) for k in ("leads_in", "contacted", "calls", "overdue", "converted")}
        fu = None if fol is None else [fol[i] for i in ids]        # read live from Zoho (runbook 3); None = could not be read
        team.update(missed_calls=None if fu is None else sum(len(x["missed"]) for x in fu), meetings=None if fu is None else sum(len(x["meetings"]) for x in fu),
                    followups_done=None if fu is None else sum(x["done"] for x in fu), followups_pending=None if fu is None else sum(x["ahead"] for x in fu))
        n_task, n_call = sum(len(r["f"]["open_tasks"]) for r in rs), sum(len(r["f"]["open_calls"]) for r in rs)
        todo = [x for n, x in ((len(unc), f"<b>{len(unc)}</b> lead(s) with no call or note yet"),
                               (n_task + n_call, f"<b>{n_task}</b> overdue task(s) and <b>{n_call}</b> overdue call(s)"),
                               (team["missed_calls"] or 0, f"<b>{team['missed_calls']}</b> missed call(s) not returned")) if n]
        d = {"manager_first": m["first"], "branch": br.replace("_", " ").title(), "tz_label": o["tz_label"], "date_label": label(day),
             "month_label": dd.strftime("%B %Y"), "target": m["target"], "mtd_retained": mtd, "day_retained": dayr, "days_left": left,
             "needed_per_day": need, "on_pace": mtd >= m["target"] * done_days / max(1, total), "team": team, "rows": rows,
             "former": former_mtd,
             "retained_list": [{"name": x["Deal_Name"], "detail": x["Counselor_Owner"]["name"], "module": "Deals", "id": x["id"]} for x in mine if x["Date_Confirmation"] == day],
             "top": [x["name"] for x in sorted(rows, key=lambda x: -x["retained"])[:3] if x["retained"]],
             "completed": [], "not_completed": todo, "uncontacted": unc, "overdue_list": ovl, "at_risk_deals": [],
             "absent": [r["user"]["full_name"] for r in rs if not r["present"]],
             "actions": [f"Retain {need} per day to reach {m['target']} this month." if need else "Target reached – keep the pace.",
                         "Make sure every new lead is contacted within 24 hours."],
             "support": [x["name"] for x in rows if x["status"].startswith("w")]}
        arows = []
        for r in rs:
            u, a_ = r["user"], attd.get(r["user"]["id"]) or {}
            if not r["present"]:
                arows.append({"name": u["full_name"], "in": "", "out": "", "status": "Absent", "note": "–"})
            elif not a_.get("half_day") and (not a_.get("first_in") or not a_.get("last_out")):
                miss = "check-in" if not a_.get("first_in") else "check-out"
                arows.append({"name": u["full_name"], "in": a_.get("first_in", ""), "out": a_.get("last_out", ""),
                              "status": "Missing " + miss, "note": "Reason asked in staff email"})
        if arows:
            d["attendance_rows"] = arows
        drows = [{"name": r["user"]["full_name"], **cg[r["user"]["id"]]["deadline"]} for r in rs
                 if (cg.get(r["user"]["id"]) or {}).get("deadline")]
        if drows:
            d["deadline_rows"] = sorted(drows, key=lambda x: x["done"] / max(1, x["target"]))
        since = (dd - timedelta(days=60))
        d["payment_requests"] = [dict(name=x.get("Deal_Name") or "Deal", id=x["id"], status=x.get("Initial_Payment_Confirmation") or "Not checked yet",
                                      reason=x.get("Reason_of_loss") if x.get("Reason_of_loss") not in (None, "None", "-None-") else "",
                                      who=next((r["user"]["full_name"] for r in rs if r["user"]["id"] == (x.get("Counselor_Owner") or {}).get("id")), ""))
                                 for x in DL.payment_requests(z, cfg, office, since) if (x.get("Counselor_Owner") or {}).get("id") in ids]
        df = branch_final(cfg, rs, DR, m["first"])
        if df:
            df["requests"] = d["payment_requests"]      # the same list the branch manager gets in the 💳 section
            df["guide"] = branch_guide(df, d.get("deadline_rows"), rs, m["first"])
            d["deadline_final"] = df
            d["terminations"] = [t for uid, t in (terms or {}).items() if uid in ids]
            for x in df["rows"]:
                t = next((t for t in d["terminations"] if t["name"] == x["name"]), None)
                if t:
                    x["warning"] = "TERMINATED – WARNING 4"
        d["zero_retained"] = [{"name": r["user"]["full_name"], "leads_assigned": len(r["f"]["leads_in"]), "leads_created": len(r["f"]["leads_new"]),
                               "calls": len(r["f"]["made"]), "mtd": sum(1 for x in mine if x["Counselor_Owner"]["id"] == r["user"]["id"])}
                              for r in rs if r["present"] and not r["f"]["retained"]
                              and (r["user"]["id"] in {str(k) for k in (cfg.get("personal_targets") or {})} or "otc" not in r["user"]["role"].lower())]
        send(z, cfg, f"branch:{br}:{day}", m["to"], f'Branch Manager Daily Report – {d["branch"]} – {label(day)}',
             EX.branch_email(d), ",".join(cfg["branch_report_cc"]), args, o["tz"], d["branch"].split()[0])

# ------------------------------------------------------------------ 3 PM REMINDER
def run_reminder(args, cfg, z):
    office = args.office
    if is_holiday_today(cfg, office) and not args.manual:
        print("Holiday – nothing sent"); return
    o = cfg["offices"][office]; tz = o["tz"]
    now = datetime.now(ZoneInfo(tz)); today = now.date().isoformat()
    users = D.staff(z, cfg, office)
    att = D.attendance(z, cfg, today, users)
    gone = {k for k, v in S.load("strike_log.json", {}).items() if (v or {}).get("terminated")}
    users = [u for u in users if u["id"] not in gone]           # runbook 12.9
    facts = D.collect(z, cfg, office, today, users)
    fol = D.followups(z, cfg, office, today, users)
    log = S.load("three_pm_log.json", {})
    log.setdefault(today, {}).setdefault(office, {})
    ltz = ZoneInfo(tz)
    for u in users:
        uid, f = u["id"], facts[u["id"]]
        if att.get(uid) in ("Leave", "Holiday", "Weekend"):
            continue
        grace = cfg.get("grace_until", {}).get(uid, "") >= today
        pend = sorted([l for l in f["leads"] if l["first_touch"] is None], key=lambda x: x["created"])
        risk = lambda l: (not grace) and l["created"].astimezone(ltz).date() < now.date()
        # WARNING RISK (runbook 8.4): lead that arrived before today, or task/call due on or before today − 2 days
        limit = (now.date() - timedelta(days=cfg["rules"]["overdue_days"])).isoformat()
        items = [{"name": l["name"], "detail": f'arrived {l["created"].astimezone(ltz).strftime("%d %b %I:%M %p")}', "module": "Leads", "id": l["id"], "risk": risk(l)} for l in pend]
        otasks = [{"name": t.get("Subject", "Task"), "detail": f'due {t.get("Due_Date")}', "module": "Tasks", "id": t["id"],
                   "risk": (not grace) and (t.get("Due_Date") or "9") <= limit} for t in f["open_tasks"]]
        ocalls = [{"name": (c.get("What_Id") or {}).get("name", "Call"), "detail": f'scheduled {(c.get("Call_Start_Time") or "")[:10]}', "module": "Calls", "id": c["id"],
                   "risk": (not grace) and (c.get("Call_Start_Time") or "9")[:10] <= limit} for c in f["open_calls"]]
        x3 = (fol or {}).get(uid) or {"due": [], "meetings": [], "missed": []}
        d = {"user_id": uid, "full_name": u["full_name"], "first_name": u["first_name"], "email": u["email"], "office": office, "tz": o["tz_label"],
             "time_label": (now.strftime("%I:%M %p").lstrip("0") if args.manual else "3:00 PM") + f' {o["tz_label"]}', "followups_ok": fol is not None, "date_label": label(today), "grace": grace, "grace_until": cfg.get("grace_until", {}).get(uid, ""),
             "counts": {"pending_leads": len(items), "overdue_calls": len(ocalls), "overdue_tasks": len(otasks), "due_today": len(x3["due"]), "meetings": len(x3["meetings"]), "missed_calls": len(x3["missed"])},
             "risk_count": sum(1 for x in items + otasks + ocalls if x["risk"]), "leads": items[:15], "overdue_calls": ocalls[:10], "overdue_tasks": otasks[:10],
             "due_today": x3["due"], "missed_calls": x3["missed"], "meetings": x3["meetings"], "backlog_count": 0, "backlog": []}
        html = EX.reminder_email(d)
        warn = ('<div style="background:#FDF2F2;border-left:5px solid #C8102E;padding:12px;font:bold 13px Arial;color:#C8102E">'
                'Everything listed below must be cleared TODAY. Any item from this reminder that is still not done at the end of today '
                'will count as a warning in tomorrow\'s report.<br><span style="font-weight:400;color:#2B2B2B">Please contact every lead created or assigned to you within 24 hours.</span></div>')
        html = html.replace("<tr><td class=\"px\" style=\"padding:22px", f'<tr><td class="px" style="padding:12px 28px 0">{warn}</td></tr><tr><td class="px" style="padding:22px', 1)
        cc = cfg["ludhiana_staff_cc"] if u["branch"] == "ludhiana" else None
        what = send(z, cfg, f"reminder:{office}:{today}:{uid}", u["email"], f'Pending Activities – 3 PM Reminder – {u["full_name"]} – {label(today)}', html, cc, args, tz, u["full_name"])
        if what == "sent":      # people Claude reminded are rebuilt next morning from the 3 PM rule (runbook 4b)
            log[today][office][uid] = [x["id"] for x in items + otasks + ocalls]
    if args.manual:
        return
    if not args.dry and not getattr(args, 'copy', False):
        keep = sorted(log)[-14:]
        S.save("three_pm_log.json", {k: log[k] for k in keep})
    try:
        send_carried_results(args, cfg, z, office, users, S.load("strike_log.json", {}))
    except Exception as e:
        print("::warning::Carried target results skipped:", str(e)[:200])

# ------------------------------------------------------------------ 7 AM PREVIEW
def run_preview(args, cfg, z):
    office = "india"
    if is_holiday_today(cfg, office) and not args.manual:
        print("Holiday – no preview"); return
    o = cfg["offices"][office]
    day = args.day or D.report_day(cfg, office)
    T.use_day(cfg, day)
    users = D.staff(z, cfg, office)
    att = D.attendance(z, cfg, day, users)
    facts = D.collect(z, cfg, office, day, users)
    strike = S.load("strike_log.json", {})
    log3 = S.load("three_pm_log.json", {}).get(day, {}).get(office)
    DR = deadline_results(z, cfg, office, day, users)
    warn, rem, other = [], [], []
    for u in users:
        uid = u["id"]
        logged = set(log3[uid]) if log3 and uid in log3 else None    # not logged -> rebuild (runbook 4b)
        misses = R.serious_misses(cfg, office, day, facts[uid], logged, set(o.get("holidays", [])))
        old = (strike.get(uid) or {}).get("level", 0)
        present = att.get(uid) in ("Present", "Not found", "Unknown")
        st, status, lab, note = R.decide(cfg, uid, day, json.loads(json.dumps(strike.get(uid))) if strike.get(uid) else None, misses, present)
        fr = (DR.get(uid) or {}).get("final")
        if fr and present:
            status, lab, note = deadline_warning(cfg, uid, day, st, status, lab, note, fr, old)
        its = [{"name": m["name"], "detail": m["detail"], "module": m["module"], "id": m["id"]} for m in misses]
        if fr and fr.get("warning"):
            its.insert(0, {"name": f'Retainment target {fr["deadline_label"]} not achieved', "detail": f'{fr["done"]} of {fr["target"]} retained',
                           "module": "Deals", "id": ""})
        br = u["branch"].replace("_", " ").title()
        if status.startswith("w"):
            warn.append({"name": u["full_name"], "branch": br, "from": R.LEVEL_TXT.get(old, str(old)), "to": lab, "items": its})
        elif status == "rem":
            rem.append({"name": u["full_name"], "branch": br, "note": note, "items": its})
        else:
            other.append(f'{u["full_name"]} – {lab.lower()}')
    html = EX.preview_email({"date_label": label(day), "send_label": "9:30 AM IST", "warn": warn, "rem": rem, "other": other})
    send(z, cfg, f"preview:{day}", cfg["test_to"], f"Warning preview – India – report day {label(day)}", html, None, args, o["tz"], "India")

# ------------------------------------------------------------------ 6 PM PT BOSS REPORT
def deadline_decisions(cfg, dd, deals, rows_by_office, snap=None):
    """Runbook 12.6: in the boss report on the first working day AFTER a deadline, list who missed it.
    Deadlines come from the dashboard Targets tab (targets.kind = 'deadline')."""
    names = {r["id"]: r["name"] for rows in rows_by_office.values() for r in rows}
    groups = {}
    for r in T.deadlines(cfg):
        end = datetime.strptime(r["end"], "%Y-%m-%d").date()
        nxt = end + timedelta(days=1)
        while nxt.weekday() == 6:
            nxt += timedelta(days=1)
        if dd == nxt:
            groups.setdefault((r["start"], r["end"]), []).append(r)
    out = []
    for (start, end_s), rows in sorted(groups.items()):
        end = datetime.strptime(end_s, "%Y-%m-%d").date(); lab = f"{end.day} {end.strftime('%b')}"
        miss = []
        for r in rows:
            done = sum(1 for x in deals if (x.get("Counselor_Owner") or {}).get("id") == r["staff_id"] and start <= x["Date_Confirmation"] <= end_s)
            done = (((snap or {}).get(end_s) or {}).get(r["staff_id"]) or {}).get("done", done)      # as announced
            if done < r["target"]:
                miss.append(f"{names.get(r['staff_id'], r['staff_id'])} {done}/{r['target']}")
        out.append(f"Everyone reached the {lab} retainment target." if not miss else
                   f"Did not reach the {lab} retainment target (result per branch below – payment requests waiting for accounts are not counted yet): " + ", ".join(miss) + ".")
    return out

def manager_review(name, flag, m, mtd, pct, need, pace, df, brs, rows):
    """Boss report: a branch that is behind its monthly pace or missed a deadline target -> problem + solution."""
    miss = [r for r in (df or {}).get("rows", []) if r["cat"] == "missed"]
    if pace and not miss:
        return None
    mgr = m["first"]
    pend = sum(len(p["pending"]) for p in brs)
    present = [r for r in rows if r["status"] != "absent"]
    zero = sum(1 for r in present if not r["retained"])
    prob, sol = [], []
    if not pace:
        prob.append(f"Behind the monthly pace: <b>{mtd} of {m['target']}</b> retained ({pct}%) – needs <b>{need} per working day</b> from now.")
    if miss:
        prob.append(f"<b>{len(miss)} of {len(df['rows'])}</b> people missed the {df['label']} target (team {df['team_done']} of {df['team_target']}): "
                    + ", ".join(f"{r['name']} {r['done']}/{r['target']}" for r in miss) + ".")
    if present:
        prob.append(f"Today <b>{zero} of {len(present)}</b> people present retained no client.")
    if pend:
        prob.append(f"<b>{pend}</b> leads in the branch still have no call or note.")
    sol.append(f"{mgr} holds a 10-minute target huddle every morning: each person's number for the day and the clients they will close.")
    if miss:
        sol.append(f"{mgr} meets {', '.join(r['name'].split()[0] for r in miss)} one by one today – reason, problems, solution and a written daily plan – and reports back to Mannveer.")
    if df and df.get("requests"):
        sol.append(f"Accounts to confirm the {len(df['requests'])} payments already requested by counselors – the fastest retained clients.")
    if pend:
        sol.append(f"Every uncontacted lead called before 1 PM; {mgr} checks it at 1 PM.")
    sol.append(f"{mgr} checks retained against each person's daily number every evening and helps the same day.")
    return {"flag": flag, "branch": name, "manager": mgr, "problems": prob, "solutions": sol}

def run_boss(args, cfg, z):
    """Same-day report for Boota Sir and Gurjot Sir (sent ~6 PM PT = next morning IST)."""
    pt = ZoneInfo(cfg["offices"]["canada"]["tz"])
    now = datetime.now(pt)
    if now.weekday() == 6 and not args.day:
        print("Sunday – no boss report"); return
    day = args.day or now.date().isoformat()
    T.use_day(cfg, day)
    dd = datetime.strptime(day, "%Y-%m-%d").date()
    first = dd.replace(day=1)
    strike = S.load("strike_log.json", {})
    lo = T.earliest_start(cfg, day, first.isoformat())
    deals_all = z.coql(f"select Counselor_Owner, Date_Confirmation from Deals where (Date_Confirmation between '{lo}' and '{day}' and Initial_Payment_Confirmation = 'Yes')")
    deals = [x for x in deals_all if x["Date_Confirmation"] >= first.isoformat()]     # this month only (targets)
    snap = S.load(SNAP, {}); fired = []
    out, targets, offices, dblocks, review = {}, [], [], [], []
    tot = dict(leads=0, calls=0, conv=0, ret=0, warn=0)
    for office in ("india", "canada"):
        o = cfg["offices"][office]
        users = D.staff(z, cfg, office)
        facts = D.collect(z, cfg, office, day, users)
        att = D.attendance(z, cfg, day, users)
        rows = []
        for u in users:
            f = facts[u["id"]]
            lvl = (strike.get(u["id"]) or {}).get("level", 0)
            ev = sorted(f["crm_events"])
            span = f'{hm(ev[0].astimezone(ZoneInfo(o["tz"])))}–{hm(ev[-1].astimezone(ZoneInfo(o["tz"])))}' if ev else "–"
            present = att.get(u["id"]) in ("Present", "Not found", "Unknown")
            stt = "absent" if not present else (f"w{min(lvl,4)}" if lvl else ("top" if len(f["retained"]) >= 2 else ("none" if not ev else "ok")))
            rows.append({"name": u["full_name"], "role": u["role"], "leads_in": len(f["leads_in"]), "calls": len(f["made"]),
                         "overdue": len(f["open_tasks"]) + len(f["open_calls"]), "converted": len(f["deals"]),
                         "crm_time": span, "status": stt, "branch": u["branch"], "id": u["id"], "retained": len(f["retained"])})
            tot["leads"] += len(f["leads_in"]); tot["calls"] += len(f["made"]); tot["conv"] += len(f["deals"]); tot["ret"] += len(f["retained"])
        out[office] = rows
        # deadline result (first working day after a deadline): who achieved / payment pending / missed
        rd = D.report_day(cfg, office, today=datetime.combine(dd, dtime(12), ZoneInfo(o["tz"])))
        DRb = deadline_results(z, cfg, office, rd, users)
        for uid, v in DRb.items():
            if v.get("final"):
                apply_snapshot(v, snap, uid)          # the result that was announced (runbook 12.9)
            fr = v.get("final")
            if fr and fr["cat"] == "missed" and f'{fr["start"]}..{fr["end"]}' in ((strike.get(uid) or {}).get("deadline_warned") or []):
                fr["warning"] = R.LEVEL_TXT[(strike.get(uid) or {}).get("level", 0)]
                if (strike.get(uid) or {}).get("terminated") == fr["end"]:
                    fr["warning"] = "TERMINATION NOTICE SENT"
                    fired.append(f'<b>{next(u["full_name"] for u in users if u["id"] == uid)}</b> – target {fr["done"]} of {fr["target"]}, Warning 4. '
                                 f'The termination notice was sent today.')
        pseudo = [{"user": u, "pending": [l for l in facts[u["id"]]["leads"] if l["first_touch"] is None]} for u in users]
        for br in sorted({r["branch"] for r in rows}):
            m = cfg["branch_managers"][br]
            ids = {r["id"] for r in rows if r["branch"] == br}
            cids = ids | set(D.former_members(z, cfg, office, br, ids))   # deactivated staff still count (23 Dec 2026)
            mtd = sum(1 for x in deals if (x.get("Counselor_Owner") or {}).get("id") in cids)
            print(f"Boss {br}: {mtd} retained this month ({mtd - sum(1 for x in deals if (x.get('Counselor_Owner') or {}).get('id') in ids)} by former staff)")
            last = dd.replace(day=calendar.monthrange(dd.year, dd.month)[1])
            hol = set(o.get("holidays", []))
            wd = lambda a, b: sum(1 for i in range((b - a).days + 1) if (a + timedelta(i)).weekday() != 6 and (a + timedelta(i)).isoformat() not in hol)
            left = max(0, wd(dd, last) - 1); tot_days = wd(first, last)
            need = math.ceil((m["target"] - mtd) / left) if left and mtd < m["target"] else 0
            pace = mtd >= m["target"] * wd(first, dd) / max(1, tot_days)
            name = br.replace("_", " ").title()
            targets.append({"flag": "🇨🇦" if office == "canada" else "🇮🇳", "name": name, "target": m["target"], "mtd": mtd,
                            "day": sum(1 for x in deals if x["Date_Confirmation"] == day and (x.get("Counselor_Owner") or {}).get("id") in cids),
                            "days_left": left, "needed_per_day": need, "on_pace": pace})
            pct = round(100 * mtd / m["target"]) if m["target"] else 0
            offices.append({"flag": targets[-1]["flag"], "name": name, "verdict": "STABLE" if pace else ("WATCH" if pct >= 50 else "HIGH PRIORITY"),
                            "rows": [("Retained this month", f"{mtd} / {m['target']}"), ("Needed per day", need),
                                     ("Team members", len(ids))]})
            brs = [p for p in pseudo if p["user"]["branch"] == br]
            df = branch_final(cfg, brs, DRb, m["first"])
            if df:
                dblocks.append(dict(df, branch=name, flag=targets[-1]["flag"]))
            item = manager_review(name, targets[-1]["flag"], m, mtd, pct, need, pace, df, brs, [r for r in rows if r["branch"] == br])
            if item:
                review.append(item)
    # Warnings issued = warning emails really sent in the last 24 h (Claude or backup), from the Zoho Mail Sent folder.
    try:
        import time
        sent = z.sent_since(int((time.time() - 86400) * 1000))
        tot["warn"] = sum(1 for m in sent if re.search(r"(WARNING \d|FINAL WARNING).*Daily CRM Report|(WARNING \d|FINAL WARNING).*Your Week", HT.unescape(m["subject"]))
                          and not re.match(r"^\[(copy|test|draft)", HT.unescape(m["subject"]), re.I) and not MANUAL_RE.search(HT.unescape(m["subject"])))
    except Exception as e:
        print("Warning count skipped:", e); tot["warn"] = "–"
    focus = sorted(targets, key=lambda t: t["mtd"] / max(1, t["target"]))[0]
    d = {"date_label": label(day), "month_label": dd.strftime("%B %Y"),
         "kpis": {"leads_assigned": tot["leads"], "calls": tot["calls"], "converted": tot["conv"], "retained": tot["ret"], "warnings": tot["warn"]},
         "decisions": [f"{focus['name']} is furthest from target ({focus['mtd']}/{focus['target']}) – needs {focus['needed_per_day']} retained per day."] + deadline_decisions(cfg, dd, deals_all, out, snap),
         "deadline_blocks": dblocks, "manager_review": review,
         "targets": targets, "offices": offices,
         "focus_text": f"<b>{focus['name']}</b> needs the most focus this month.",
         "india": out["india"], "canada": out["canada"],
         "insights": [f"{tot['calls']} calls completed and {tot['ret']} clients retained today across all offices."],
         "repeat": [], "termination": fired}
    send(z, cfg, f"boss:{day}", ",".join(cfg["boss_to"]), f"Daily Sales Team CRM Report – {label(day)}", EE.boss_email(d),
         None, args, cfg["offices"]["canada"]["tz"], "")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["staff", "reminder", "preview", "boss", "filing", "filing4pm", "filingevening", "marketing"])
    ap.add_argument("--office", default="india", choices=["india", "canada"])
    ap.add_argument("--day"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--copy", action="store_true", help="send every email ONLY to Mannveer (to forward); never changes warning levels")
    ap.add_argument("--phase", choices=["morning", "final"], help="TEST / --dry only: show the result-day notice or the result emails now")
    ap.add_argument("--result-only", action="store_true", help="only the result-day emails (does nothing on other days)")
    ap.add_argument("--window", help="only run if local hour is in this range, e.g. 9-10 (for DST-safe cron)")
    args = ap.parse_args()
    args.manual = None                  # set only by send_now.py (dashboard "Send" button)
    cfg = cfg_load()
    if args.phase and not (cfg["test_mode"] or args.dry):
        sys.exit("--phase is only for TEST_MODE=1 or --dry: real result emails always follow the clock")
    T.load(cfg)
    if args.window:
        lo, hi = map(int, args.window.split("-"))
        office = "canada" if args.mode == "boss" else args.office
        h = datetime.now(ZoneInfo(cfg["offices"][office]["tz"])).hour
        if not lo <= h <= hi:
            # GitHub sometimes starts scheduled runs hours late. Sending a 9:30 report at night would be wrong, so skip –
            # but show it as a yellow warning in the Actions page instead of a silent green tick.
            print(f"::warning::Started late – outside local window {args.window} (local hour {h}). Nothing sent by this run.")
            sys.exit(0)
    # Weekly look + Kiro motto (themes.py). Text only; never changes numbers. A dry run does not save the motto.
    TH.setup(cfg, datetime.now(ZoneInfo(cfg["offices"]["canada" if args.mode == "boss" else args.office]["tz"])).date(),
             save=not args.dry)
    z = Zoho(cfg)
    if args.mode == "marketing":                     # marketing team daily lead report (worker/src/marketing.py), job=marketing
        import marketing as MK
        MK.run(args, cfg, z, send, label)
    elif args.mode == "filingevening":                 # 5:15 PM summary for the filing head (worker/src/filing_head.py)
        import filing_head as FH
        FH.run_evening(args, cfg, z, send, label)
    elif args.mode in ("filing", "filing4pm"):        # India filing department (worker/src/filing.py)
        import filing as FL
        FL.run(args, cfg, z, send, label, "daily" if args.mode == "filing" else "4pm")
    else:
        {"staff": run_staff, "reminder": run_reminder, "preview": run_preview, "boss": run_boss}[args.mode](args, cfg, z)
