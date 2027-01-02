"""Collect everything one report needs from Zoho, for one office and one report day."""
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

def P(s):
    """Parse Zoho ISO datetime (with offset)."""
    return datetime.fromisoformat(s) if s else None

def day_window(tz, day):
    z = ZoneInfo(tz)
    d = datetime.strptime(day, "%Y-%m-%d")
    a = datetime.combine(d, dtime(0, 0, 0), z)
    b = datetime.combine(d, dtime(23, 59, 59), z)
    return a, b

def iso(dt):
    return dt.isoformat(timespec="seconds")

def report_day(cfg, office, today=None):
    """Previous calendar day in the office time zone; Monday -> Saturday; skip holidays."""
    o = cfg["offices"][office]
    now = today or datetime.now(ZoneInfo(o["tz"]))
    d = (now - timedelta(days=1)).date()
    while d.weekday() == 6 or d.isoformat() in o.get("holidays", []):
        d -= timedelta(days=1)
    return d.isoformat()

def branch_of(cfg, office, uid):
    if office == "canada":
        return "surrey_canada"
    return "karnal" if uid in cfg["branches"]["karnal"] else "ludhiana"

def staff(z, cfg, office):
    o = cfg["offices"][office]
    out = []
    for u in z.users():
        rid = (u.get("role") or {}).get("id")
        if rid not in o["roles"] or u["id"] in cfg["out_of_scope_users"] or u.get("status") != "active":
            continue
        out.append({"id": u["id"], "full_name": u.get("full_name", "").strip(" ."), "first_name": (u.get("first_name") or u.get("full_name", "")).split()[0],
                    "email": (u.get("email") or "").lower(), "role": (u.get("role") or {}).get("name", ""),
                    "branch": branch_of(cfg, office, u["id"])})
    return sorted(out, key=lambda s: (s["branch"], s["full_name"]))

_MEMBERS = {}

def branch_members_all(z, cfg, office):
    """Mannveer 23 Dec 2026 (runbook 3b): everyone who has one of this office's report roles – ALSO DEACTIVATED users –
    as {branch: {user_id: full_name}}. Branch retained totals (branch manager + boss reports) count the deals of all of
    them, so deactivating someone never lowers the branch total. Cached per run."""
    if office not in _MEMBERS:
        o, out = cfg["offices"][office], {}
        for u in z.users("AllUsers"):
            if (u.get("role") or {}).get("id") in o["roles"] and u["id"] not in cfg["out_of_scope_users"]:
                out.setdefault(branch_of(cfg, office, u["id"]), {})[u["id"]] = (u.get("full_name") or "").strip(" .")
        _MEMBERS[office] = out
    return _MEMBERS[office]

def former_members(z, cfg, office, branch, active_ids):
    """{id: name} of this branch's report-role users who are not in today's active list (deactivated)."""
    return {k: v for k, v in branch_members_all(z, cfg, office).get(branch, {}).items() if k not in active_ids}

_RETAINED = None

def retained_links(z):
    """Runbook 4a.1: ids of retained deals (Initial_Payment_Confirmation = 'Yes', any date), their contacts, and the
    leads converted into them (last 90 days). Activities linked to any of these never count. Cached per run."""
    global _RETAINED
    if _RETAINED is not None:
        return _RETAINED
    ids = set()
    try:
        deals = z.coql("select Contact_Name from Deals where Initial_Payment_Confirmation = 'Yes'")
        dids = {d["id"] for d in deals}
        ids |= dids | {(d.get("Contact_Name") or {}).get("id") for d in deals}
        since = (datetime.now(ZoneInfo("Asia/Kolkata")) - timedelta(days=90)).isoformat(timespec="seconds")
        for l in z.coql(f"select Converted_Deal from Leads where (Converted__s = true and Converted_Date_Time >= '{since}')"):
            if (l.get("Converted_Deal") or {}).get("id") in dids:
                ids.add(l["id"])
        ids.discard(None)
        print(f"Retained-client exclusion: {len(dids)} retained deals, {len(ids)} linked ids")
    except Exception as e:
        print("Retained-client exclusion skipped (query failed):", str(e)[:200])
    _RETAINED = ids
    return ids

def converted_leads(z, A, B):
    """Leads created between A and B that were already converted to a deal. Zoho's normal Leads query hides
    converted leads, so without this a lead assigned and converted on the same day is not counted at all."""
    try:
        return z.coql(f"select Owner, Created_By, Created_Time from Leads where (Converted__s = true and Created_Time between '{A}' and '{B}')")
    except Exception as e:
        print("Converted leads skipped (query failed):", str(e)[:200]); return []

def collect(z, cfg, office, day, users):
    """Per-user facts for the report day + live pending state."""
    o = cfg["offices"][office]; tz = o["tz"]
    a, b = day_window(tz, day)
    A, B = iso(a), iso(b)
    ws = datetime.combine(datetime.strptime(cfg["rules"]["warning_window_start"], "%Y-%m-%d"), dtime(0), ZoneInfo(tz))
    today = datetime.now(ZoneInfo(tz)).date().isoformat()
    skip = retained_links(z)          # runbook 4a.1: retained clients never count as overdue / pending
    conv = converted_leads(z, A, B)   # converted leads still count as assigned / created that day
    res = {}
    for u in users:
        uid = u["id"]
        q = lambda s: z.coql(s.replace("{U}", uid).replace("{A}", A).replace("{B}", B))
        leads_in = q("select Full_Name, Created_Time, Lead_Source from Leads where (Owner = '{U}' and Created_Time between '{A}' and '{B}')")
        leads_new = q("select Created_Time from Leads where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')")
        leads_in += [x for x in conv if (x.get("Owner") or {}).get("id") == uid]
        leads_new += [x for x in conv if (x.get("Created_By") or {}).get("id") == uid]
        leads_mod = q("select Modified_Time from Leads where (Modified_By = '{U}' and Modified_Time between '{A}' and '{B}')")
        notes = q("select Created_Time, Parent_Id from Notes where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')")
        calls = q("select Created_Time, Call_Start_Time, Call_Duration, Call_Type, Outgoing_Call_Status, What_Id from Calls where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')")
        tasks = q("select Created_Time from Tasks where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')")
        deals = q("select Deal_Name, Created_Time from Deals where (Created_By = '{U}' and Created_Time between '{A}' and '{B}')")
        dmod = q("select Modified_Time from Deals where (Modified_By = '{U}' and Modified_Time between '{A}' and '{B}')")
        retained = q("select Deal_Name from Deals where (Counselor_Owner = '{U}' and Date_Confirmation = '" + day + "' and Initial_Payment_Confirmation = 'Yes')")
        # Runbook 3: calls made = Owner = user, Call_Start_Time in window, has duration, not Missed
        owned_calls = q("select Call_Start_Time, Call_Duration, Call_Type, Outgoing_Call_Status, What_Id from Calls where (Owner = '{U}' and Call_Start_Time between '{A}' and '{B}')")
        made = [c for c in owned_calls if c.get("Call_Duration") and c.get("Call_Type") != "Missed" and c.get("Outgoing_Call_Status") != "Cancelled"]
        # Runbook 3: calls scheduled = created by user in window, start later than creation, no duration
        sched = [c for c in calls if not c.get("Call_Duration") and c.get("Call_Start_Time") and P(c["Call_Start_Time"]) > P(c["Created_Time"])
                 and c.get("Outgoing_Call_Status") != "Cancelled"]
        crm_events = [P(x["Created_Time"]) for x in leads_new + notes + calls + tasks + deals] + \
                     [P(x["Modified_Time"]) for x in leads_mod + dmod]
        # warning-window leads owned now, with first touch time
        owned = q("select Full_Name, Created_Time, Lead_Source from Leads where (Owner = '{U}' and Created_Time >= '" + iso(ws) + "')")
        ids = [l["id"] for l in owned]
        touch = {}
        if ids:
            for c in z.coql_in("select What_Id, Created_Time, Outgoing_Call_Status from Calls where What_Id in ({ids})", ids):
                if c.get("Outgoing_Call_Status") == "Cancelled" or not c.get("What_Id"):
                    continue
                k, t = c["What_Id"]["id"], P(c["Created_Time"])
                touch[k] = min(touch.get(k, t), t)
            for n in z.coql_in("select Parent_Id, Created_Time from Notes where Parent_Id in ({ids})", ids):
                k, t = (n.get("Parent_Id") or {}).get("id"), P(n["Created_Time"])
                if k:
                    touch[k] = min(touch.get(k, t), t)
        leads = [{"id": l["id"], "name": l.get("Full_Name") or "Lead", "source": l.get("Lead_Source") or "",
                  "created": P(l["Created_Time"]), "first_touch": touch.get(l["id"])} for l in owned if l["id"] not in skip]
        # open tasks / scheduled calls due in the warning window
        # Runbook 3: overdue = Due_Date BEFORE today (local), not completed. Tasks due today or later are not overdue.
        open_tasks = [t for t in q("select Subject, Due_Date, Status, What_Id, Who_Id from Tasks where (Owner = '{U}' and Due_Date >= '" + cfg["rules"]["warning_window_start"] + "' and Status not in ('Completed'))")
                      if (t.get("Due_Date") or "9999") < today]
        open_calls = q("select Call_Start_Time, Outgoing_Call_Status, What_Id, Who_Id from Calls where (Owner = '{U}' and Outgoing_Call_Status = 'Overdue')")
        res[uid] = {"user": u, "leads_in": leads_in, "leads_new": leads_new, "notes": notes, "made": made, "sched": sched,
                    "tasks_created": tasks, "deals": deals, "retained": retained, "crm_events": [e for e in crm_events if e],
                    "leads": leads, "open_tasks": open_tasks, "open_calls": open_calls,
                    "breakdown": {"lead updates": len(leads_mod), "leads created": len(leads_new), "notes": len(notes),
                                  "calls": len(calls), "tasks": len(tasks), "deal updates": len(dmod)}}
    # drop activities of retained clients (runbook 4a.1)
    linked = lambda x: (x.get("What_Id") or {}).get("id") in skip or (x.get("Who_Id") or {}).get("id") in skip
    for r in res.values():
        r["open_tasks"] = [t for t in r["open_tasks"] if not linked(t)]
        r["open_calls"] = [c for c in r["open_calls"] if not linked(c)]
    # drop activities whose lead is now owned by Reema (runbook 4a.3)
    what = {i.get("What_Id", {}).get("id") for r in res.values() for i in r["open_tasks"] + r["open_calls"] if i.get("What_Id")}
    what.discard(None)
    if what:
        reema = {l["id"] for l in z.coql_in("select Owner from Leads where id in ({ids})", list(what))
                 if (l.get("Owner") or {}).get("id") == cfg["reema_user_id"]}
        for r in res.values():
            r["open_tasks"] = [t for t in r["open_tasks"] if (t.get("What_Id") or {}).get("id") not in reema]
            r["open_calls"] = [c for c in r["open_calls"] if (c.get("What_Id") or {}).get("id") not in reema]
    return res

def followups(z, cfg, office, day, users):
    """Runbook 3, read live (2 Jan 2027 – before, these lines were fixed at 0). None if Zoho could not be read: the email then
    leaves the lines out instead of showing a number that was not checked.
    {uid: {missed: [calls not returned], meetings: [Events of the day], done: n tasks completed that day,
           ahead: n open tasks due today or later, due: [open tasks + scheduled calls due on `day`]}}"""
    tz = cfg["offices"][office]["tz"]
    a, b = day_window(tz, day); A, B = iso(a), iso(b)
    today = datetime.now(ZoneInfo(tz)).date().isoformat()
    own = ",".join(f"'{u['id']}'" for u in users)
    out = {u["id"]: {"missed": [], "meetings": [], "done": 0, "ahead": 0, "due": []} for u in users}
    oid = lambda x: (x.get("Owner") or {}).get("id")
    wid = lambda x: (x.get("What_Id") or {}).get("id")
    try:
        skip = retained_links(z)
        calls = z.coql(f"select Call_Start_Time, Call_Type, Call_Duration, Outgoing_Call_Status, What_Id, Who_Id, Owner from Calls where (Owner in ({own}) and Call_Start_Time between '{A}' and '{B}')")
        tasks = z.coql(f"select Subject, Due_Date, What_Id, Who_Id, Owner from Tasks where ((Owner in ({own}) and Due_Date >= '{min(day, today)}') and Status not in ('Completed'))")
        done = z.coql(f"select Closed_Time, Owner from Tasks where ((Owner in ({own}) and Status = 'Completed') and Closed_Time between '{A}' and '{B}')")
        events = z.coql(f"select Event_Title, Start_DateTime, Owner from Events where (Owner in ({own}) and Start_DateTime between '{A}' and '{B}')")
        # missed calls: returned = a later call or note on the same record
        missed = [c for c in calls if c.get("Call_Type") == "Missed"]
        recs = [wid(c) for c in missed if wid(c)]
        later = {}
        if recs:
            for c in z.coql_in("select What_Id, Call_Start_Time, Call_Type, Call_Duration from Calls where What_Id in ({ids})", recs):
                if c.get("Call_Type") != "Missed" and c.get("Call_Duration") and c.get("Call_Start_Time"):
                    later.setdefault(wid(c), []).append(P(c["Call_Start_Time"]))
            for n in z.coql_in("select Parent_Id, Created_Time from Notes where Parent_Id in ({ids})", recs):
                later.setdefault((n.get("Parent_Id") or {}).get("id"), []).append(P(n["Created_Time"]))
        # open work due on the day (runbook 4a: retained clients and leads now owned by Reema do not count)
        sched = [c for c in calls if c.get("Call_Type") != "Missed" and not c.get("Call_Duration") and c.get("Outgoing_Call_Status") == "Scheduled"]
        linked = lambda x: wid(x) in skip or (x.get("Who_Id") or {}).get("id") in skip
        what = {wid(x) for x in tasks + sched if wid(x)}
        reema = {l["id"] for l in z.coql_in("select Owner from Leads where id in ({ids})", list(what)) if oid(l) == cfg["reema_user_id"]} if what else set()
        ok = lambda x: oid(x) in out and not linked(x) and wid(x) not in reema
    except Exception as e:
        print("::warning::Follow-up numbers left out (Zoho query failed):", type(e).__name__); return None
    tm = lambda v: P(v).astimezone(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0")
    for c in missed:
        if oid(c) in out and not any(t > P(c["Call_Start_Time"]) for t in later.get(wid(c), [])):
            out[oid(c)]["missed"].append({"name": (c.get("What_Id") or c.get("Who_Id") or {}).get("name") or "Caller not saved in CRM",
                                          "detail": tm(c["Call_Start_Time"]), "module": "Calls", "id": c["id"], "risk": False})
    for e in events:
        if oid(e) in out:
            out[oid(e)]["meetings"].append({"name": e.get("Event_Title") or "Meeting", "detail": tm(e["Start_DateTime"]), "module": "Events", "id": e["id"], "risk": False})
    for t in done:
        if oid(t) in out:
            out[oid(t)]["done"] += 1
    for t in tasks:
        if ok(t):
            out[oid(t)]["ahead"] += (t.get("Due_Date") or "") >= today
            if t.get("Due_Date") == day:
                out[oid(t)]["due"].append({"name": t.get("Subject") or "Task", "detail": "task due today", "module": "Tasks", "id": t["id"], "risk": False})
    for c in sched:
        if ok(c):
            out[oid(c)]["due"].append({"name": (c.get("What_Id") or {}).get("name") or "Call", "detail": "call at " + tm(c["Call_Start_Time"]), "module": "Calls", "id": c["id"], "risk": False})
    return out

def sign_times(z, cfg, office, day, users):
    """{user_id: [datetime,...]} of Zoho Sign requests sent on the report day."""
    a, b = day_window(cfg["offices"][office]["tz"], day)
    try:
        reqs = z.sign_requests(int(a.timestamp() * 1000), int(b.timestamp() * 1000))
    except Exception as e:
        print("Sign skipped:", e); return {}
    by_local = {}
    for u in users:
        by_local[u["email"].split("@")[0]] = u["id"]
    out = {}
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    for r in reqs:
        local = (r.get("owner", {}).get("owner_email") or "").lower().split("@")[0]
        if local in by_local:
            out.setdefault(by_local[local], []).append(datetime.fromtimestamp(int(r["created_time"]) / 1000, tz))
    return out

def _t(v, tz=None, src=None):
    """'05-Dec-2026 09:52 AM' / '09:52 AM' / '-' -> '9:52 AM' or ''.
    Zoho People returns every time in India time (`responseTimezone`, here src), also for the Canada staff:
    with tz the time is changed to that office's local time (runbook 12.1, 24 Dec 2026)."""
    v = (v or "").strip()
    if v in ("", "-", "--"):
        return ""
    if tz:
        try:
            t = datetime.strptime(v, "%d-%b-%Y %I:%M %p").replace(tzinfo=ZoneInfo(src or "Asia/Kolkata"))
            return t.astimezone(ZoneInfo(tz)).strftime("%I:%M %p").lstrip("0")
        except (ValueError, KeyError):   # time without a date, or an unknown zone name: show it as Zoho sent it
            print("Attendance time not converted (unexpected format)")
    v = v.split(" ", 1)[1] if v[:2].isdigit() and "-" in v[:7] else v
    return v.lstrip("0")

def attendance_detail(z, cfg, day, users):
    """{user_id: {status, first_in, last_out, worked, half_day}} for the report day (Zoho People, read-only)."""
    try:
        att = z.attendance(day)
    except Exception as e:
        print("Attendance detail skipped:", e); return {}
    out = {}
    for u in users:
        det = att.get(u["email"])
        if not det:
            continue
        status = det.get("Status") or ""
        tz = cfg["offices"]["canada"]["tz"] if u.get("branch") == "surrey_canada" else None   # Canada only: Surrey time
        src = det.get("responseTimezone")
        out[u["id"]] = {"status": status, "first_in": _t(det.get("FirstIn"), tz, src), "last_out": _t(det.get("LastOut"), tz, src),
                        "worked": det.get("TotalHours") or det.get("WorkingHours") or "",
                        "half_day": "half" in status.lower() or "half" in str(det.get("LeaveStatus", "")).lower()}
    return out

def staff_dates(state):
    """{email: {birthday: YYYY-MM-DD, joined: YYYY-MM-DD}} cached from Zoho People (worker_state 'staff_dates.json')."""
    return state.load("staff_dates.json", {})

def attendance(z, cfg, day, users):
    try:
        att = z.attendance(day)
    except Exception as e:
        print("Attendance skipped:", e); return {u["id"]: "Unknown" for u in users}
    out = {}
    for u in users:
        det = att.get(u["email"])
        if not det:
            out[u["id"]] = "Not found"
        elif det.get("FirstIn") not in (None, "-", ""):
            out[u["id"]] = "Present"
        else:
            out[u["id"]] = det.get("Status", "Unknown")
    return out
