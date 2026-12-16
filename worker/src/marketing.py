"""MARKETING TEAM daily email (Mannveer 17 Dec 2026) – 9:30 AM IST, Mon–Sat, report day = yesterday (India day).

Own GitHub job `marketing` (`run.py marketing --office india --window 9-13`), started by pg_cron at 9:31 AM IST; it queues
behind the 9:30 India staff run (same concurrency group) and is sent right after it. Watchdog + self-heal cover it.
Recipients: settings.yaml → marketing.to (Reema, Rakesh). `marketing.live: false` = TEST, only Mannveer.

Sections (all read-only from Zoho, every number from this run):
 1. Sales team lead report of yesterday – all 3 offices (Ludhiana, Karnal, Surrey/Canada), roles Counselor, OTC,
    Manager Canada Team, Sales Canada Team:
      leads created · leads assigned · leads marked COLD · retained (paid) · new leads still untouched on
      Reema / Rakesh / Boota / Mannveer (no call and no note).
 2. Branch tables (Ludhiana → Karnal → Surrey/Canada): name, role, created yesterday, cold yesterday,
    leads they own this month, created this month (incl. cold), retained (paid) this month, ROI % and rank.
 3. Every lead marked COLD yesterday: team member, lead, phone, last note.

COLD = Lead_Type set to "Cold" (follow-up section); a workflow then moves the lead to Reema Rawalia, whose job is to
make it hot again and give it back to the team. Who made it cold + when is read from each lead's Zoho history.
"""
import html as HT
import re
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import data as D

BR_ORDER = [("ludhiana", "Ludhiana"), ("karnal", "Karnal"), ("surrey_canada", "Surrey (Canada)")]


def _first_day(day):
    return day.replace(day=1)


def team(cfg, z):
    """Counselor + OTC (India) and Manager/Sales Canada Team users with their branch."""
    out = []
    for office in ("india", "canada"):
        for u in D.staff(z, cfg, office):
            out.append(dict(u, office=office))
    return out


def phone(x):
    return (x.get("Mobile") or x.get("Phone") or "").strip()


def cold_leads(z, a, b, now):
    """Leads whose Lead Type was changed to Cold between a and b – from the Zoho history (who did it, when)."""
    cand = z.coql("select Full_Name, Phone, Mobile, Owner, Office_Location, Lead_Type, Created_Time, Created_By from Leads "
                  f"where (Lead_Type = 'Cold' and Modified_Time between '{D.iso(a)}' and '{D.iso(now)}')")
    out = []
    for x in cand:
        try:
            hist = z.timeline("Leads", x["id"], pages=2)
        except Exception as e:
            print("History skipped for one lead:", type(e).__name__); continue
        for ev in hist:
            t = D.P(ev.get("audited_time"))
            if not t or not (a <= t <= b):
                continue
            if any(fh.get("api_name") == "Lead_Type" and (fh.get("_value") or {}).get("new") == "Cold"
                   for fh in ev.get("field_history") or []):
                who = ev.get("done_by") or {}
                out.append({"id": x["id"], "lead": (x.get("Full_Name") or "Lead").strip(), "phone": phone(x),
                            "office": x.get("Office_Location") or "–", "by_id": who.get("id"), "by": (who.get("name") or "").strip(" ."),
                            "at": t, "created": D.P(x.get("Created_Time"))})
                break
    out.sort(key=lambda r: r["at"])
    return out


def last_notes(z, ids):
    """{lead_id: latest note text} (plain text, max 160 characters)."""
    out = {}
    if not ids:
        return out
    for n in z.coql_in("select Parent_Id, Note_Content, Created_Time from Notes where Parent_Id in ({ids})", list(ids)):
        k = (n.get("Parent_Id") or {}).get("id")
        if not k:
            continue
        if k not in out or n["Created_Time"] > out[k][0]:
            out[k] = (n["Created_Time"], n.get("Note_Content") or "")
    return {k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", HT.unescape(v[1]))).strip()[:160] for k, v in out.items()}


def untouched(z, cfg, a, b):
    """Leads created on the day, still owned by Reema / Rakesh / Boota / Mannveer, with no call and no note yet."""
    owners = cfg["marketing"]["watch_owners"]
    own = ",".join(f"'{i}'" for i in owners)
    rows = z.coql("select Full_Name, Phone, Mobile, Owner, Lead_Source, Office_Location, Created_Time from Leads "
                  f"where (Owner in ({own}) and Created_Time between '{D.iso(a)}' and '{D.iso(b)}')")
    if not rows:
        return []
    ids = [r["id"] for r in rows]
    touched = set()
    for c in z.coql_in("select What_Id, Outgoing_Call_Status from Calls where What_Id in ({ids})", ids):
        if c.get("What_Id") and c.get("Outgoing_Call_Status") != "Cancelled":
            touched.add(c["What_Id"]["id"])
    for n in z.coql_in("select Parent_Id from Notes where Parent_Id in ({ids})", ids):
        if n.get("Parent_Id"):
            touched.add(n["Parent_Id"]["id"])
    names = {k: v for k, v in owners.items()}
    return [{"id": r["id"], "lead": (r.get("Full_Name") or "Lead").strip(), "phone": phone(r),
             "owner": names.get((r.get("Owner") or {}).get("id"), "–"), "source": r.get("Lead_Source") or "–",
             "office": r.get("Office_Location") or "–", "created": D.P(r["Created_Time"])}
            for r in rows if r["id"] not in touched]


PROPER_NOTE = 20      # a "proper" call note has at least this many characters (not just "ok" / "busy")
MIN_CALLS = 5         # fewer completed calls yesterday → not suggested
MIN_NOTED = 0.5       # under half the calls with a proper note → not suggested


def suggestions(cfg, z, users, U, a, b):
    """Who should get the best leads (Mannveer 17 Dec). Per member, yesterday: completed calls and how many of them
    have a proper note (same person, same lead, same day, >= PROPER_NOTE characters); plus ROI this month (filled in
    build). Score = 40% note quality + 40% ROI + 20% activity. Not suggested: < MIN_CALLS calls, or a current warning."""
    import state as S
    W = f"between '{D.iso(a)}' and '{D.iso(b)}'"
    calls = z.coql(f"select Owner, What_Id, Description, Call_Duration, Call_Type, Outgoing_Call_Status from Calls "
                   f"where (Owner in ({U}) and Call_Start_Time {W})")
    notes = z.coql(f"select Created_By, Parent_Id, Note_Content from Notes where (Created_By in ({U}) and Created_Time {W})")
    good = set()
    for n in notes:
        if len((n.get("Note_Content") or "").strip()) >= PROPER_NOTE and n.get("Parent_Id"):
            good.add(((n.get("Created_By") or {}).get("id"), n["Parent_Id"].get("id")))
    strike = S.load("strike_log.json", {})
    out = {}
    for u in users:
        uid = u["id"]
        mine = [c for c in calls if (c.get("Owner") or {}).get("id") == uid and c.get("Call_Duration")
                and c.get("Call_Type") != "Missed" and c.get("Outgoing_Call_Status") != "Cancelled"]
        noted = sum(1 for c in mine if len((c.get("Description") or "").strip()) >= PROPER_NOTE
                    or (c.get("What_Id") and (uid, c["What_Id"].get("id")) in good))
        out[uid] = {"calls": len(mine), "noted": noted, "warning": int((strike.get(uid) or {}).get("level", 0) or 0)}
    return out


def build(cfg, z, day, cold_pre=None):
    tz = ZoneInfo(cfg["offices"]["india"]["tz"])
    now = datetime.now(tz)
    d = datetime.strptime(day, "%Y-%m-%d").date()
    a, b = D.day_window(cfg["offices"]["india"]["tz"], day)
    m0 = datetime.combine(_first_day(d), dtime(0), tz)
    users = team(cfg, z)
    ids = [u["id"] for u in users]
    U = ",".join(f"'{i}'" for i in ids)
    W = lambda s, e: f"between '{D.iso(s)}' and '{D.iso(e)}'"

    created_y = z.coql(f"select Created_By, Owner from Leads where (Created_By in ({U}) and Created_Time {W(a, b)})")
    assigned_y = z.coql(f"select Owner, Created_By from Leads where (Owner in ({U}) and Created_Time {W(a, b)})")
    created_m = z.coql(f"select Created_By from Leads where (Created_By in ({U}) and Created_Time {W(m0, b)})")
    owned_m = z.coql(f"select Owner from Leads where (Owner in ({U}) and Created_Time {W(m0, b)})")
    ret_y = z.coql("select Counselor_Owner, Deal_Name from Deals where (Initial_Payment_Confirmation = 'Yes' and "
                   f"Date_Confirmation = '{day}')")
    ret_m = z.coql("select Counselor_Owner from Deals where (Initial_Payment_Confirmation = 'Yes' and "
                   f"Date_Confirmation between '{_first_day(d).isoformat()}' and '{day}')")
    cold = ([dict(c) for c in cold_pre if a <= c["at"] <= b] if cold_pre is not None else cold_leads(z, a, b, now))
    notes = last_notes(z, [c["id"] for c in cold])
    for c in cold:
        c["note"] = notes.get(c["id"], "")
    unt = untouched(z, cfg, a, b)
    team_set = set(ids)
    given_in = sum(1 for x in assigned_y if (x.get("Created_By") or {}).get("id") not in team_set)
    moved_out = sum(1 for x in created_y if (x.get("Owner") or {}).get("id") not in team_set)
    sugg = suggestions(cfg, z, users, U, a, b)

    cnt = lambda rows, key, uid: sum(1 for x in rows if (x.get(key) or {}).get("id") == uid)
    per = []
    for u in users:
        uid = u["id"]
        cm, rm = cnt(created_m, "Created_By", uid), cnt(ret_m, "Counselor_Owner", uid)
        per.append({"id": uid, "name": u["full_name"], "role": u["role"], "branch": u["branch"],
                    "created_y": cnt(created_y, "Created_By", uid), "assigned_y": cnt(assigned_y, "Owner", uid),
                    "cold_y": sum(1 for c in cold if c["by_id"] == uid), "owned_m": cnt(owned_m, "Owner", uid),
                    "created_m": cm, "ret_y": cnt(ret_y, "Counselor_Owner", uid), "ret_m": rm,
                    "roi": round(100.0 * rm / cm, 1) if cm else (100.0 if rm else 0.0)})
    # rank inside each branch: ROI, then retained this month, then created this month
    for br, _ in BR_ORDER:
        rows = sorted([p for p in per if p["branch"] == br], key=lambda p: (-p["roi"], -p["ret_m"], -p["created_m"], p["name"]))
        for i, p in enumerate(rows, 1):
            p["rank"] = i

    sg = []
    max_calls = max([v["calls"] for v in sugg.values()] or [1]) or 1
    for p in per:
        v = sugg.get(p["id"], {})
        p.update({"calls_y": v.get("calls", 0), "noted_y": v.get("noted", 0), "warning": v.get("warning", 0)})
        if p["calls_y"] < MIN_CALLS or p["warning"] or p["noted_y"] < MIN_NOTED * p["calls_y"]:
            continue
        q = p["noted_y"] / p["calls_y"]
        p["score"] = round(40 * q + 40 * min(p["roi"], 25) / 25 + 20 * p["calls_y"] / max_calls, 1)
        sg.append(p)
    top = {br: sorted([p for p in sg if p["branch"] == br], key=lambda p: -p["score"])[:3] for br, _ in BR_ORDER}
    sugg = {br: [{"id": p["id"], "name": p["name"], "role": p["role"], "calls": p["calls_y"], "noted": p["noted_y"],
                  "roi": p["roi"], "ret_m": p["ret_m"], "score": p["score"]} for p in t] for br, t in top.items()}

    team_ids = set(ids)
    by_branch = {u["id"]: u["branch"] for u in users}
    tot = {br: {"created": sum(p["created_y"] for p in per if p["branch"] == br),
                "assigned": sum(p["assigned_y"] for p in per if p["branch"] == br),
                "cold": sum(p["cold_y"] for p in per if p["branch"] == br),
                "ret": sum(p["ret_y"] for p in per if p["branch"] == br)} for br, _ in BR_ORDER}
    return {"day": day, "date_label": d.strftime("%A, %d %b %Y"), "month_label": d.strftime("%B %Y"),
            "per": per, "tot": tot, "cold": cold, "untouched": unt,
            "cold_all": len(cold), "cold_team": sum(1 for c in cold if c["by_id"] in team_ids),
            "ret_all": len(ret_y), "created_all": len(created_y), "assigned_all": len(assigned_y),
            "given_in": given_in, "moved_out": moved_out, "suggest": sugg,
            "watch_names": list((cfg.get("marketing") or {}).get("watch_owners", {}).values())}


def save_to_dashboard(data):
    """Store the report in Supabase `marketing_daily` (dashboard Marketing tab). Times become text. Never fails the run."""
    import json, requests
    import state as S
    try:
        url, h = S._sb()
        if not url:
            return
        base = url.rsplit("/rest/v1/", 1)[0] + "/rest/v1/marketing_daily"
        body = json.loads(json.dumps({"day": data["day"], "data": data, "updated_at": datetime.utcnow().isoformat() + "Z"},
                                     default=lambda o: o.isoformat() if hasattr(o, "isoformat") else str(o)))
        r = requests.post(base, headers=h, params={"on_conflict": "day"}, json=body, timeout=30)
        print("Marketing data saved for the dashboard" if r.status_code < 300 else f"::warning::Marketing data not saved ({r.status_code})")
    except Exception as e:
        print("::warning::Marketing data not saved:", type(e).__name__)


def backfill(cfg, z, first, last):
    """Dashboard history (Mannveer 17 Dec): build + save every day first..last (no email). Cold-lead history is read
    once for the whole range, then split by day."""
    tz = cfg["offices"]["india"]["tz"]
    a0, _ = D.day_window(tz, first)
    _, b1 = D.day_window(tz, last)
    pre = cold_leads(z, a0, b1, datetime.now(ZoneInfo(tz)))
    print(f"Backfill {first} .. {last}: {len(pre)} cold-lead changes found")
    d, end = datetime.strptime(first, "%Y-%m-%d").date(), datetime.strptime(last, "%Y-%m-%d").date()
    while d <= end:
        try:
            save_to_dashboard(build(cfg, z, d.isoformat(), pre))
            print("saved", d.isoformat())
        except Exception as e:
            print(f"::warning::day {d.isoformat()} skipped: {type(e).__name__}")
        d += timedelta(days=1)


def run(args, cfg, z, send, label):
    import marketing_engine as ME
    mk = cfg.get("marketing") or {}
    if not mk.get("enabled"):
        return
    tz = cfg["offices"]["india"]["tz"]
    import state as S
    if args.day and ":" in args.day:                 # --day 2026-11-01:2026-12-16 → dashboard history only, never an email
        first, last = args.day.split(":", 1)
        return backfill(cfg, z, first, last)
    today = datetime.now(ZoneInfo(tz)).date()
    day = args.day or D.report_day(cfg, "india")
    if args.dry:                                     # data only: dashboard row, no email (also the Sunday run for Saturday)
        save_to_dashboard(build(cfg, z, day)); print("Marketing data only (no email):", day); return
    if (today.weekday() == 6 or today.isoformat() in cfg["offices"]["india"].get("holidays", [])) and not (args.day or args.force):
        print("Sunday / India holiday – no marketing email"); return
    test = cfg["test_mode"] or not mk.get("live")
    if S.already_sent(("test:" if test else "") + f"marketing:{day}") and not args.force:
        print("Marketing email already sent for this day – skipped"); return
    data = build(cfg, z, day)
    save_to_dashboard(data)
    html = ME.marketing_email(data)
    live = bool(mk.get("live"))
    saved = cfg["test_mode"]
    cfg["test_mode"] = saved or not live           # TEST (Mannveer only) until marketing.live = true
    try:
        res = send(z, cfg, f"marketing:{day}", mk["to"], f"Daily Sales Team Lead Report – {label(day)}", html,
                   mk.get("cc"), args, tz, "")   # who="" – subject has no person name
    finally:
        cfg["test_mode"] = saved
    print(f"Marketing email: {res} ({'LIVE' if live and not saved else 'TEST – Mannveer only'})")
