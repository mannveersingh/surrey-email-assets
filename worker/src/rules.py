"""Warning rules (runbook sections 4, 4a, 4b). The code decides every warning – never the AI."""
from datetime import datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

LEVEL_TXT = {0: "REMINDER", 1: "WARNING 1", 2: "WARNING 2", 3: "WARNING 3", 4: "FINAL WARNING", 5: "MANAGEMENT REVIEW"}

def _hours_excluding(start, end, skip_days):
    """Hours between start and end, not counting whole skipped dates (holidays / absent days)."""
    if not start or not end or end <= start:
        return 0
    h = (end - start).total_seconds() / 3600
    d = start.date()
    while d <= end.date():
        if d.isoformat() in skip_days:
            day_a = datetime.combine(d, dtime(0), start.tzinfo); day_b = day_a + timedelta(days=1)
            ov = (min(end, day_b) - max(start, day_a)).total_seconds() / 3600
            h -= max(0, ov)
        d += timedelta(days=1)
    return h

def serious_misses(cfg, office, day, facts, logged_ids=None, skip_days=()):
    """Return list of missed items for one user on the report day (runbook 4b).
    logged_ids: lead/task/call ids from that day's 3 PM log (None = rebuild)."""
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    d = datetime.strptime(day, "%Y-%m-%d")
    three = datetime.combine(d, dtime(cfg["rules"]["reminder_hour"], 0), tz)
    end = datetime.combine(d, dtime(23, 59, 59), tz)
    misses = []
    for l in facts["leads"]:
        pending_at_3 = l["created"] < three and (l["first_touch"] is None or l["first_touch"] > three)
        if logged_ids is not None:
            pending_at_3 = l["id"] in logged_ids
        if not pending_at_3:
            continue
        cleared = l["first_touch"] is not None and l["first_touch"] <= end
        if cleared:
            continue
        if _hours_excluding(l["created"], end, skip_days) < cfg["rules"]["lead_hours"]:
            continue
        misses.append({"kind": "lead", "module": "Leads", "id": l["id"], "name": l["name"],
                       "detail": f'arrived {l["created"].strftime("%d %b %I:%M %p")}, still no call/note'})
    limit = (d - timedelta(days=cfg["rules"]["overdue_days"] + 1)).date().isoformat()
    for t in facts["open_tasks"]:
        if t.get("Due_Date") and t["Due_Date"] <= limit and (logged_ids is None or t["id"] in logged_ids):
            misses.append({"kind": "task", "module": "Tasks", "id": t["id"], "name": t.get("Subject") or "Task",
                           "detail": f'due {t["Due_Date"]}, still open'})
    for c in facts["open_calls"]:
        st = (c.get("Call_Start_Time") or "")[:10]
        if st and st <= limit and (logged_ids is None or c["id"] in logged_ids):
            misses.append({"kind": "call", "module": "Calls", "id": c["id"], "name": (c.get("What_Id") or {}).get("name", "Call"),
                           "detail": f'scheduled {st}, still not done'})
    return misses

def paused(cfg, uid, day):
    """True if Mannveer paused warnings for this user on this report day (settings.yaml → warning_pause)."""
    p = (cfg.get("warning_pause") or {}).get(uid)
    return bool(p) and day >= str(p.get("from", ""))

def decide(cfg, uid, day, state, misses, present):
    """Return (new_state, status, label, note). state = {level, reminded, last_strike, last_judged, clean_days}.

    Safe to call more than once for the same day: if this report day was already judged (by Claude or by an
    earlier backup run), the level is NOT raised again – the status is rebuilt from the saved level."""
    s = dict(state or {"level": 0, "reminded": False, "last_strike": None, "clean_days": 0})
    s.setdefault("level", 0)
    if not present:
        return s, "absent", "ABSENT", "Absent – no strike."
    if cfg.get("grace_until", {}).get(uid, "") >= day:
        return s, "new", "NEW – TRAINING", "Grace period – no warning."
    rel = cfg.get("relief", {}).get(day)
    if rel and uid in rel["users"]:
        return s, "relief", "RELIEF", rel["message"]
    if paused(cfg, uid, day):
        if not misses:
            if s.get("last_judged") != day:
                s["clean_days"] = s.get("clean_days", 0) + 1
            s["last_judged"] = day
            return s, "ok", "ALL CLEAR", ""
        s.update(clean_days=0, last_strike=day, last_judged=day, reminded=True)
        return s, "rem", "SERIOUS MISS – REMINDER", "SERIOUS MISS – REMINDER. Clear every item below today."
    already = s.get("last_judged") == day or (misses and s.get("last_strike") == day)
    if already:
        if not misses:
            return s, "ok", "ALL CLEAR", ""
        lvl = s["level"]
        if lvl == 0:
            return s, "rem", "REMINDER", "First serious miss – reminder only."
        return s, f"w{lvl}", LEVEL_TXT[lvl], f"Serious miss after being told – {LEVEL_TXT[lvl]}."
    s["last_judged"] = day
    if not misses:
        s["clean_days"] = s.get("clean_days", 0) + 1
        if s["clean_days"] >= cfg["rules"]["clean_days_reset"]:
            s.update(level=0, reminded=False)
        return s, "ok", "ALL CLEAR", ""
    s["clean_days"] = 0; s["last_strike"] = day
    if s["level"] == 0 and not s.get("reminded"):
        s["reminded"] = True
        return s, "rem", "REMINDER", "First serious miss – reminder only."
    s["level"] = min(5, s["level"] + 1)
    return s, f'w{s["level"]}', LEVEL_TXT[s["level"]], f'Serious miss after being told – {LEVEL_TXT[s["level"]]}.'
