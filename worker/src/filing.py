"""India FILING DEPARTMENT emails (added 13 Dec 2026, Mannveer).

  python src/run.py filing       --office india     # 10:00 AM IST – daily report for the report day (yesterday)
  python src/run.py filing4pm    --office india     # 4:00 PM IST  – reminder: today's collection so far + serious misses

Who:  the filing officers in settings.yaml → filing.members (deal Owner = the officer). CC filing.cc (Charan).
What (all read-only from Zoho, every number from this run):
  • Attendance – check-in / check-out from Zoho People (same block as the counselor emails).
  • Collection – SUM of Second_Payment2 on deals OWNED by the officer with Second_Payment_Confermation = 'Yes',
    counted on Second_Payment_Date_Confirmation. Indian Rupee only (other currencies are listed, not added).
    Daily target / monthly target from the dashboard "Filing targets" tab (Supabase filing_targets).
    Daily total >= daily target → "Target achieved"; below → "SERIOUS MISS" (logged in worker_state filing_log.json,
    so it can become a warning later – no warning level is changed today).
  • Target period (e.g. 11–20 Dec ₹5,28,000): collected in the period, still pending, working days left → needed per day.
  • Where to collect: open deals at "Second Payment Request" / "Application in process" whose second payment is
    not confirmed – deal, client phone, group code, amount, link.
  • 24-hour stage rule: a deal assigned to the officer must reach "Document Request" or later within 24 hours.
    Assigned time = latest Owner change (or stage → Caseworker Assigned) in the deal's Zoho history, else creation.
    Still before Document Request after 24 h = SERIOUS MISS, listed with every detail.
Test / live: filing.live false → every email goes ONLY to Mannveer marked [TEST] (shows the real To / CC).
"""
import json
import math
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import requests

import data as D
import state as S

INR = (None, "", "-None-", "Indian Rupee")


# ------------------------------------------------------------------ helpers
def inr(x):
    """Indian digit grouping: 528000 -> ₹5,28,000."""
    n = int(round(float(x or 0)))
    neg, s = n < 0, str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-₹" if neg else "₹") + s


def amount(d):
    try:
        return float(d.get("Second_Payment2") or 0)
    except (TypeError, ValueError):
        return 0.0


def due(d):
    """Amount still to collect = NOC_Balance (Mannveer 13 Dec 2026). Zero or negative = nothing due."""
    try:
        return max(0.0, float(d.get("NOC_Balance") or 0))
    except (TypeError, ValueError):
        return 0.0


def phone(d):
    return (d.get("Contact_Name.Mobile") or d.get("Contact_Name.Phone") or "").strip()


def working_days(cfg, a, b):
    """Working days (Mon–Sat minus India holidays) from date a to b inclusive."""
    hol = set(cfg["offices"]["india"].get("holidays", []))
    n, d = 0, a
    while d <= b:
        if d.weekday() != 6 and d.isoformat() not in hol:
            n += 1
        d += timedelta(days=1)
    return n


def targets(cfg, uid, day):
    """Target period running on `day` for this officer: {"target","daily","start","end"} or None.
    A row = one period start_date..end_date (Mannveer 13 Dec: 11–20 Dec ₹5,28,000, ₹66,000 a day).
    Personal row beats the team default (staff_id null). With no running period the daily fallback is used."""
    f = cfg["filing"]
    best = {}
    try:
        url, key = __import__("os").environ.get("SUPABASE_URL"), __import__("os").environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if url and key:
            if "_filing_rows" not in cfg:
                h = {"apikey": key, **({} if key.startswith("sb_") else {"Authorization": f"Bearer {key}"})}
                r = requests.get(url.rstrip("/") + "/rest/v1/filing_targets", headers=h, timeout=30,
                                 params={"select": "staff_id,start_date,end_date,period_target,daily_target"})
                r.raise_for_status()
                cfg["_filing_rows"] = r.json()
                print(f"Filing targets: {len(cfg['_filing_rows'])} rows from the dashboard")
    except Exception as e:
        print("::warning::Filing targets: dashboard not reachable, using settings.yaml –", type(e).__name__)
        cfg["_filing_rows"] = []
    for r in cfg.get("_filing_rows", []):
        if r["start_date"] <= day and (not r.get("end_date") or day <= r["end_date"]):
            k = r.get("staff_id") or "*"
            if k not in best or r["start_date"] > best[k]["start_date"]:
                best[k] = r
    r = best.get(uid) or best.get("*")
    if r:
        return {"target": float(r["period_target"]), "daily": float(r["daily_target"]),
                "start": r["start_date"], "end": r.get("end_date")}
    return None


# ------------------------------------------------------------------ data (read-only)
def team(cfg, z):
    members = {str(k): v.lower() for k, v in cfg["filing"]["members"].items()}
    out = []
    for u in z.users():
        if u["id"] in members and u.get("status") == "active":
            out.append({"id": u["id"], "full_name": " ".join(w[:1].upper() + w[1:] for w in (u.get("full_name") or "").strip(" .").split()),
                        "first_name": (u.get("first_name") or u.get("full_name") or "").split()[0].strip(" .").capitalize(),
                        "email": (u.get("email") or members[u["id"]]).lower()})
    # a member missing from Zoho users (renamed / inactive) is simply skipped – printed as a count only
    print(f"Filing team: {len(out)} of {len(members)} active in Zoho")
    return out


def collections(z, ids, a, b):
    """Confirmed second payments of these owners between dates a and b (inclusive)."""
    own = ",".join(f"'{i}'" for i in ids)
    return z.coql("select Deal_Name, Owner, Stage, Group_Code, Second_Payment2, Payment_Currency, Second_Payment_Date_Confirmation, NOC_Balance "
                  f"from Deals where ((Owner in ({own}) and Second_Payment_Confermation = 'Yes') "
                  f"and Second_Payment_Date_Confirmation between '{a}' and '{b}')")


def open_deals(z, ids, stages):
    own = ",".join(f"'{i}'" for i in ids)
    st = ",".join(f"'{s}'" for s in stages)
    return z.coql("select Deal_Name, Owner, Stage, Group_Code, Second_Payment2, Payment_Currency, Second_Payment_Confermation, NOC_Balance, "
                  "Contact_Name.Phone, Contact_Name.Mobile, Created_Time, Modified_Time "
                  f"from Deals where (Owner in ({own}) and Stage in ({st}))")


def assigned_at(z, deal):
    """When the deal reached its current owner: latest Owner change, or latest change of Stage to Caseworker Assigned,
    from the deal's Zoho history. Falls back to the deal's creation time."""
    try:
        for ev in z.timeline("Deals", deal["id"]):
            for fh in ev.get("field_history") or []:
                api = fh.get("api_name")
                new = (fh.get("_value") or {}).get("new")
                if api == "Owner" or (api == "Stage" and new == "Caseworker Assigned"):
                    return D.P(ev["audited_time"]), "history"
    except Exception as e:
        print("Timeline skipped for one deal:", type(e).__name__)
    return D.P(deal.get("Created_Time")), "created"


def crm_activity(z, uid, a, b):
    """Times of every saved CRM action by this officer between a and b (deal edits, notes, calls, tasks). Read-only."""
    A, B = D.iso(a), D.iso(b)
    q = lambda s: z.coql(s.replace("{U}", uid).replace("{A}", A).replace("{B}", B))
    ev, kinds = [], {}
    for name, sql, col in [
            ("deal updates", "select Modified_Time from Deals where (Modified_By = '{U}' and Modified_Time between '{A}' and '{B}')", "Modified_Time"),
            ("notes", "select Created_Time from Notes where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')", "Created_Time"),
            ("calls", "select Created_Time from Calls where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')", "Created_Time"),
            ("tasks", "select Created_Time from Tasks where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')", "Created_Time"),
            ("contact updates", "select Modified_Time from Contacts where (Modified_By = '{U}' and Modified_Time between '{A}' and '{B}')", "Modified_Time")]:
        try:
            rows = q(sql)
        except Exception as e:
            print("CRM activity part skipped:", name, type(e).__name__); rows = []
        kinds[name] = len(rows)
        ev += [D.P(r[col]) for r in rows if r.get(col)]
    return ev, kinds


MISSING_FIELDS = [("Group_Code", "Group code"), ("NOC_Balance", "NOC balance"), ("Payment_Currency", "Payment currency")]


def missing_fields(d):
    out = [lab for f, lab in MISSING_FIELDS if d.get(f) in (None, "", "-None-")]
    if not phone(d):
        out.append("Client phone (contact)")
    return out


def plan(opps, need):
    """Shortest list of clients whose NOC balance covers `need` (biggest balances first, Second Payment Request first)."""
    pick, tot = [], 0.0
    for o in sorted(opps, key=lambda r: (r["stage"] != "Second Payment Request", -r["amount"])):
        if tot >= need:
            break
        pick.append(o); tot += o["amount"]
    return pick, tot


# ------------------------------------------------------------------ build one officer's data
def build(cfg, z, mode, users):
    tz = ZoneInfo(cfg["offices"]["india"]["tz"])
    now = datetime.now(tz)
    today = now.date()
    rd = cfg.get("_filing_day") or (D.report_day(cfg, "india") if mode == "daily" else today.isoformat())
    rday = datetime.strptime(rd, "%Y-%m-%d").date()
    first = rday.replace(day=1)          # widest window we may need (period may start earlier – see below)
    ids = [u["id"] for u in users]
    f = cfg["filing"]

    six = []
    d = rday
    while len(six) < 6:
        if d.weekday() != 6 and d.isoformat() not in cfg["offices"]["india"].get("holidays", []):
            six.append(d)
        d -= timedelta(days=1)
    six = six[::-1]
    targets(cfg, "*", rday.isoformat())                  # loads the rows once
    starts = [x["start_date"] for x in cfg.get("_filing_rows", []) if x["start_date"] <= rday.isoformat()]
    lo = min([first, six[0]] + [datetime.strptime(x, "%Y-%m-%d").date() for x in starts])
    skip = set(f.get("never_count_stages") or [])   # Hold = client not paying for a reason → never counted or listed
    paid = [x for x in collections(z, ids, lo.isoformat(), today.isoformat()) if x.get("Stage") not in skip]
    opp = [x for x in open_deals(z, ids, f["collect_from_stages"]) if due(x) > 0 and x.get("Stage") not in skip]
    early = [x for x in open_deals(z, ids, f["before_document_request"]) if x.get("Stage") not in skip]
    act_a, act_b = D.day_window(cfg["offices"]["india"]["tz"], rday.isoformat())
    try:      # Zoho Forms entries submitted by the officers (separate read-only token)
        forms_recs = z.forms_records(act_a.astimezone(ZoneInfo("UTC")), min(act_b, now).astimezone(ZoneInfo("UTC")))
        forms_ok = True
    except Exception as e:
        print("Forms skipped:", type(e).__name__); forms_recs, forms_ok = [], False
    att = D.attendance_detail(z, cfg, rday.isoformat(), users)

    # month end / days left (after the report day for the 10 AM email; including today for the 4 PM email)

    out = {}
    for u in users:
        uid = u["id"]
        mine = [x for x in paid if (x.get("Owner") or {}).get("id") == uid]
        inr_rows = [x for x in mine if x.get("Payment_Currency") in INR]
        other = [x for x in mine if x.get("Payment_Currency") not in INR]
        day_rows = [x for x in inr_rows if x.get("Second_Payment_Date_Confirmation") == rday.isoformat()]
        tp = targets(cfg, uid, rday.isoformat())
        daily = tp["daily"] if tp else float(cfg["filing"]["fallback_daily_target"])
        monthly = tp["target"] if tp else 0.0           # period target (name kept for the template)
        p_start = datetime.strptime(tp["start"], "%Y-%m-%d").date() if tp else rday
        p_end = datetime.strptime(tp["end"], "%Y-%m-%d").date() if tp and tp.get("end") else rday
        mtd_rows = [x for x in inr_rows if p_start.isoformat() <= (x.get("Second_Payment_Date_Confirmation") or "") <= rday.isoformat()]
        days_left = working_days(cfg, rday + timedelta(days=1) if mode == "daily" else today, p_end) if tp else 0
        days_total = working_days(cfg, p_start, p_end) if tp else 0
        collected = sum(amount(x) for x in day_rows)
        mtd = sum(amount(x) for x in mtd_rows)
        pending = max(0.0, monthly - mtd)
        trend = [{"day": d.strftime("%a"), "date": d.strftime("%d %b"),
                  "amount": sum(amount(x) for x in inr_rows if x.get("Second_Payment_Date_Confirmation") == d.isoformat())} for d in six]

        # where to collect
        o = [x for x in opp if (x.get("Owner") or {}).get("id") == uid]
        o.sort(key=lambda x: (x.get("Stage") != "Second Payment Request", -due(x)))
        opps = [{"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or "–", "phone": phone(x),
                 "stage": x.get("Stage"), "amount": due(x), "currency": x.get("Payment_Currency"),
                 "missing": missing_fields(x)} for x in o]

        # 24-hour stage rule
        misses, soon = [], []
        for x in [x for x in early if (x.get("Owner") or {}).get("id") == uid]:
            at, src = assigned_at(z, x)
            if not at:
                continue
            hrs = (now - at.astimezone(tz)).total_seconds() / 3600
            row = {"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or "–", "phone": phone(x),
                   "stage": x.get("Stage"), "assigned": at.astimezone(tz).strftime("%d %b %Y, %I:%M %p").replace(" 0", " "),
                   "hours": int(hrs), "source": src}
            if hrs >= 24:
                misses.append(row)
            else:
                row["hours_left"] = max(1, int(24 - hrs))
                soon.append(row)          # still inside 24 h – must be moved before the time runs out
        misses.sort(key=lambda r: -r["hours"]); soon.sort(key=lambda r: -r["hours"])

        # deals with empty important fields (opportunities + newly assigned)
        mine_open = [x for x in o] + [x for x in early if (x.get("Owner") or {}).get("id") == uid]
        gaps = [{"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "missing": missing_fields(x)} for x in mine_open]
        gaps = [g for g in gaps if g["missing"]]

        # what is needed today and which clients cover it
        need_today = max(0.0, daily - collected) if mode == "4pm" else daily
        per_day = math.ceil(pending / days_left) if days_left and pending else 0
        need = max(need_today, per_day if mode == "daily" else 0)
        pick, pick_tot = plan(opps, need)

        # time in Zoho apps (CRM measured from saved work; Forms / WorkDrive need extra Zoho permission – see AGENTS §4b)
        a_end = min(act_b, now) if mode == "4pm" else act_b
        ev, kinds = crm_activity(z, uid, act_a, a_end)
        fm = [D.P(x["time"] + "Z") for x in forms_recs if x["email"] == u["email"].lower()]
        fnames = sorted({x["form"] for x in forms_recs if x["email"] == u["email"].lower()})
        apps = [{"name": "CRM", "minutes": sorted(e.astimezone(tz).hour * 60 + e.astimezone(tz).minute for e in ev),
                 "detail": ", ".join(f"{v} {k}" for k, v in kinds.items() if v) or "No saved CRM work"},
                {"name": "Forms", "minutes": sorted(e.astimezone(tz).hour * 60 + e.astimezone(tz).minute for e in fm),
                 "detail": (f"{len(fm)} form entr{'y' if len(fm) == 1 else 'ies'} submitted" + (": " + ", ".join(fnames[:3]) if fnames else "")) if fm else "No form submitted",
                 **({} if forms_ok else {"status": "na", "note": "Could not be read this time"})},
                {"name": "WorkDrive", "minutes": [], "status": "na", "note": "Tracked by management in WorkDrive reports"}]

        out[uid] = {
            "user": u, "mode": mode, "report_day": rday.isoformat(), "date_label": rday.strftime("%A, %d %b %Y"),
            "month_label": rday.strftime("%B %Y"), "attendance": att.get(uid),
            "daily_target": daily, "collected": collected, "met": collected >= daily,
            "shortfall": max(0.0, daily - collected),
            "collections": [{"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or "–",
                             "stage": x.get("Stage"), "amount": amount(x)} for x in sorted(day_rows, key=lambda x: -amount(x))],
            "other_currency": [{"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "amount": amount(x),
                                "currency": x.get("Payment_Currency")} for x in other
                               if x.get("Second_Payment_Date_Confirmation") == rday.isoformat()],
            "monthly_target": monthly, "mtd": mtd, "month_pending": pending, "days_left": days_left,
            "period": ({"start": p_start.strftime("%d %b"), "end": p_end.strftime("%d %b %Y"), "days": days_total,
                        "label": f"{p_start.day}–{p_end.strftime('%d %b %Y').lstrip('0')}"} if tp else None),
            "per_day_needed": math.ceil(pending / days_left) if days_left and pending else 0,
            "trend": trend, "opportunities": opps, "misses": misses, "due_soon": soon,
            "need": need, "plan": pick, "plan_total": pick_tot, "pipeline_due": sum(x["amount"] for x in opps),
            "gaps": gaps, "apps": apps,
        }
    return out


# ------------------------------------------------------------------ run
def run(args, cfg, z, send, label, mode):
    import filing_engine as FE
    tz = cfg["offices"]["india"]["tz"]
    today = datetime.now(ZoneInfo(tz)).date()
    if (today.weekday() == 6 or today.isoformat() in cfg["offices"]["india"].get("holidays", [])) and not (args.day or args.force):
        print("Sunday / India holiday – no filing email"); return
    if args.day:
        cfg["_filing_day"] = args.day                # manual re-run for another report day
    users = team(cfg, z)
    if not users:
        raise SystemExit("No filing officers found in Zoho – nothing sent")
    data = build(cfg, z, mode, users)
    live = bool(cfg["filing"].get("live"))
    saved_tm = cfg["test_mode"]
    cfg["test_mode"] = saved_tm or not live          # filing stays TEST (Mannveer only) until filing.live = true
    log = S.load("filing_log.json", {})
    for uid, d in data.items():          # misses already listed in the 4 PM reminder of the report day = warning
        if mode == "daily":
            shown = set(((log.get(d["report_day"]) or {}).get("_4pm") or {}).get(uid) or [])
            d["warned"] = [m["id"] for m in d["misses"] if m["id"] in shown]
    sent = 0
    try:
        for uid, d in data.items():
            u = d["user"]
            # Mannveer 13 Dec: every officer gets the email, also without check-in / check-out (the email asks why)
            if getattr(args, "manual", None):
                d["time_label"] = datetime.now(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0")
            html = FE.filing_email(d)
            if mode == "daily":
                key, subj = f"filing:{d['report_day']}:{uid}", f"Filing Daily Report – {u['full_name']} – {label(d['report_day'])}"
            else:
                key, subj = f"filing4pm:{d['report_day']}:{uid}", f"Filing 4 PM Reminder – {u['full_name']} – {label(d['report_day'])}"
            res = send(z, cfg, key, u["email"], subj, html, cfg["filing"]["cc"], args, tz, u["full_name"])
            sent += res in ("sent", "test", "copy")
            if res == "sent" and mode == "daily":       # only a real live send is logged (future warnings)
                log.setdefault(d["report_day"], {})[uid] = {"collected": d["collected"], "target": d["daily_target"],
                                                             "met": d["met"], "stage_misses": [m["id"] for m in d["misses"]],
                                                             "warnings": d.get("warned") or []}
            if res == "sent" and mode == "4pm":         # what the officer was reminded about (live only)
                log.setdefault(d["report_day"], {}).setdefault("_4pm", {})[uid] = [m["id"] for m in d["misses"]]
        # filing head (Charan) – team report, CC Ludhiana branch manager (Mannveer 14 Dec)
        if mode == "daily":
            import filing_head as FH
            try:
                un = FH.unassigned(z, cfg, tz)
            except Exception as e:
                print("Caseworker list skipped:", type(e).__name__); un = []
            warn = [(d["user"]["full_name"], len(d["warned"])) for d in data.values() if d.get("warned")]
            any_d = next(iter(data.values()))
            res = send(z, cfg, f"filinghead:{any_d['report_day']}:head", cfg["filing"]["head"],
                       f"Filing Head Daily Report – Team Performance & Actions – {label(any_d['report_day'])}",
                       FH.head_email(cfg, data, un, warn),
                       cfg["filing"]["head_cc"], args, tz, cfg["filing"].get("head_name") or "Charan")
            sent += res in ("sent", "test", "copy")
    finally:
        cfg["test_mode"] = saved_tm
    if not args.dry and not getattr(args, "copy", False) and not getattr(args, "manual", None) and log:
        S.save("filing_log.json", dict(sorted(log.items())[-60:]))
    # Actions logs of this public repo are public: counts only, never amounts, names or phone numbers
    print(f"Filing {mode}: {sent} email(s) ({'LIVE' if live and not saved_tm else 'TEST – Mannveer only'})")
