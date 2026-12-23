"""RESULT DAY (Mannveer, 21 Dec 2026) – runbook 12.9.

On a date listed in settings.yaml → result_day, one branch does NOT get its 9:30 AM emails. Instead:
  9:30 AM   the branch manager gets a short "Result Day Notice": pending work until payments_until (11:30 AM), result at send_at (12:00 PM)
  12:00 PM  everybody in the branch gets the normal daily email WITH the target result, and the branch manager gets the
            full report (who got what). The 11:30 AM job does this: it waits, reads fresh data and sends at send_at.
The next day everything is back to the normal 9:30 AM emails by itself.

Payments confirmed on the result day itself (up to the moment the data is read) still count for the old target.
All Zoho queries are read-only. The public Actions log only ever shows totals – never a person (AGENTS rule 6).
"""
import math, os, time
from datetime import date, datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import data as D

PREPARE_MIN = 14          # start reading Zoho this many minutes before the send time (data + texts take ~6–10 min)
JOIN_MIN = 45             # a run that starts this close to the send time waits for it; earlier runs = morning notice


def hold(cfg, office, now=None):
    """The result-day entry for today (office local date) or None."""
    now = now or datetime.now(ZoneInfo(cfg["offices"][office]["tz"]))
    h = (cfg.get("result_day") or {}).get(now.date().isoformat())
    return dict(h, date=now.date().isoformat()) if h and h.get("office", "india") == office else None


def send_at(cfg, h):
    tz = ZoneInfo(cfg["offices"][h.get("office", "india")]["tz"])
    hh, mm = map(int, str(h["send_at"]).split(":"))
    return datetime.combine(date.fromisoformat(h["date"]), dtime(hh, mm), tz)


def phase(cfg, h, forced=None, now=None):
    """'morning' = too early for the result (notice to the branch manager only) · 'final' = result emails."""
    if forced:
        return forced
    at = send_at(cfg, h)
    return "final" if (now or datetime.now(at.tzinfo)) >= at - timedelta(minutes=JOIN_MIN) else "morning"


def wait_until(when, what):
    left = (when - datetime.now(when.tzinfo)).total_seconds()
    if left > 0:
        print(f"Result day: waiting {math.ceil(left / 60)} min ({what} {when.strftime('%I:%M %p').lstrip('0')})", flush=True)
        time.sleep(left)


# ------------------------------------------------------------------ LEADS OF THE MONTH (received = clients + cold + pending)
def _stored_cold(first, last):
    """Cold-lead changes already saved per day for the dashboard Marketing tab (Supabase marketing_daily)."""
    import requests, state as S
    url, h = S._sb()
    if not url:
        return [], None
    r = requests.get(url.rsplit("/rest/v1/", 1)[0] + "/rest/v1/marketing_daily", headers=h, timeout=30,
                     params=[("select", "day,data"), ("day", f"gte.{first}"), ("day", f"lte.{last}")])
    r.raise_for_status()
    rows = {str(x["day"])[:10]: x["data"] for x in r.json()}
    return [c for x in rows.values() for c in x.get("cold") or []], set(rows)


def lead_month(z, cfg, office, users):
    """{user_id: {received, cold, clients, pending, month}} for leads created this month. The four numbers always add up:
    received = clients (converted) + cold + pending. A cold lead moves to marketing, so it is found by WHO made it cold."""
    import marketing as MK
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    now = datetime.now(tz)
    m0 = datetime.combine(now.date().replace(day=1), dtime(0), tz)
    A, B = D.iso(m0), D.iso(now)
    conv = z.coql(f"select Owner, Created_Time from Leads where (Converted__s = true and Created_Time between '{A}' and '{B}')")
    stored, have = [], set()
    try:
        stored, have = _stored_cold(m0.date().isoformat(), now.date().isoformat())
        have = have or set()
    except Exception as e:
        print("Saved cold leads not readable, reading them all from Zoho:", type(e).__name__)
    cold = [(c["id"], c.get("by_id"), D.P(str(c.get("created") or "")) if c.get("created") else None) for c in stored]
    d, missing = m0.date(), []
    while d <= now.date():
        if d.isoformat() not in have or d == now.date():
            missing.append(d)
        d += timedelta(days=1)
    if missing:        # days not saved yet (today, yesterday's Sunday …) – live from the Zoho history
        a = datetime.combine(missing[0], dtime(0), tz)
        cold += [(c["id"], c["by_id"], c["created"]) for c in MK.cold_leads(z, a, now, now)]
    out = {}
    for u in users:
        uid = u["id"]
        own = z.coql(f"select Lead_Type, Created_Time from Leads where (Owner = '{uid}' and Created_Time between '{A}' and '{B}')")
        mine = {x["id"] for x in own}
        won = {x["id"] for x in conv if (x.get("Owner") or {}).get("id") == uid}
        in_name = {x["id"] for x in own if x.get("Lead_Type") == "Cold"}
        all_conv = {x["id"] for x in conv}
        moved = {i for i, by, cr in cold if by == uid and cr and cr >= m0} - mine - all_conv
        c, p = len(in_name | moved), len(mine - in_name - won)
        out[uid] = {"received": c + p + len(won), "cold": c, "clients": len(won), "pending": p, "month": now.strftime("%B")}
    return out


# ------------------------------------------------------------------ TERMINATION
def may_terminate(uid, fr):
    """Mannveer named the person privately: GitHub secret TERMINATION_APPROVED = "<user id>:<deadline yyyy-mm-dd>".
    The repo and its logs are public, so the name is never written in code, settings, logs or commits.
    Without the secret the letter is only a draft to Mannveer."""
    return f'{uid}:{fr["end"]}' in (os.environ.get("TERMINATION_APPROVED") or "").replace(" ", "").split(",")


def activity(z, cfg, office, users, start, end):
    """{user_id: {days[...], per-day averages}} – what was really saved in Zoho between two dates (working days only)."""
    t0 = time.time()
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    hol = cfg["offices"][office].get("holidays", [])
    days, d = [], date.fromisoformat(start)
    while d <= date.fromisoformat(end):
        if d.weekday() != 6 and d.isoformat() not in hol:
            days.append(d)
        d += timedelta(days=1)
    a = datetime.combine(days[0], dtime(0), tz); b = datetime.combine(days[-1], dtime(23, 59, 59), tz)
    A, B = D.iso(a), D.iso(b)
    att = {d: z.attendance(d.isoformat()) for d in days}
    conv = D.converted_leads(z, A, B)
    deals = z.coql(f"select Counselor_Owner, Date_Confirmation from Deals where (Date_Confirmation between '{days[0]}' and '{days[-1]}' and Initial_Payment_Confirmation = 'Yes')")
    forms = None
    try:
        utc = ZoneInfo("UTC")
        forms = z.forms_records(a.astimezone(utc), b.astimezone(utc))
    except Exception as e:
        print("Forms activity skipped:", type(e).__name__)
    loc = lambda s: D.P(s).astimezone(tz)
    def person(u):
        uid = u["id"]
        q = lambda s: z.coql(s.replace("{U}", uid).replace("{W}", f"between '{A}' and '{B}'"))
        calls = [c for c in q("select Call_Start_Time, Call_Duration, Call_Type, Outgoing_Call_Status from Calls where (Owner = '{U}' and Call_Start_Time {W})")
                 if c.get("Call_Duration") and c.get("Call_Type") != "Missed" and c.get("Outgoing_Call_Status") != "Cancelled"]
        notes = q("select Created_Time from Notes where (Created_By = '{U}' and Created_Time {W})")
        leads = q("select Created_Time from Leads where (Owner = '{U}' and Created_Time {W})") + [x for x in conv if (x.get("Owner") or {}).get("id") == uid]
        ev = [loc(x["Created_Time"]) for x in notes]
        for mod in ("Calls", "Tasks", "Deals", "Leads"):
            ev += [loc(x["Created_Time"]) for x in q(f"select Created_Time from {mod} where (Created_By = '{{U}}' and Created_Time {{W}})")]
        for mod in ("Leads", "Deals"):
            ev += [loc(x["Modified_Time"]) for x in q(f"select Modified_Time from {mod} where (Modified_By = '{{U}}' and Modified_Time {{W}})")]
        local = u["email"].split("@")[0]
        rows = []
        for d in days:
            de = att[d].get(u["email"]) or {}
            atz = cfg["offices"][office]["tz"] if office == "canada" else None; src = de.get("responseTimezone")
            fi, lo = D._t(de.get("FirstIn"), atz, src), D._t(de.get("LastOut"), atz, src)
            e = sorted(x for x in ev if x.date() == d)
            rows.append({"day": d.strftime("%a"), "date": d.strftime("%d %b"), "in": fi, "out": lo,
                         "present": bool(fi or e), "status": de.get("Status") or "",
                         "leads": sum(1 for x in leads if loc(x["Created_Time"]).date() == d),
                         "calls": sum(1 for c in calls if loc(c["Call_Start_Time"]).date() == d),
                         "notes": sum(1 for x in notes if loc(x["Created_Time"]).date() == d),
                         "retained": sum(1 for x in deals if (x.get("Counselor_Owner") or {}).get("id") == uid and x["Date_Confirmation"] == d.isoformat()),
                         "hours": len({x.hour for x in e}),
                         "first": e[0].strftime("%I:%M %p").lstrip("0") if e else "", "last": e[-1].strftime("%I:%M %p").lstrip("0") if e else ""})
        pres = [r for r in rows if r["present"]]
        n = max(1, len(pres)); s = lambda k: sum(r[k] for r in pres)
        return {"days": rows, "present": len(pres), "work_days": len(days), "leads": s("leads"), "calls": s("calls"), "notes": s("notes"),
                    "retained": sum(r["retained"] for r in rows), "calls_pd": round(s("calls") / n, 1), "notes_pd": round(s("notes") / n, 1),
                    "hours_pd": round(s("hours") / n, 1), "no_activity": sum(1 for r in pres if not r["hours"]),
                    "missing": sum(1 for r in pres if r["in"] and not r["out"] or r["out"] and not r["in"]),
                    "forms": sum(1 for f in forms if f["email"].split("@")[0] == local) if forms is not None else None}
    from concurrent.futures import ThreadPoolExecutor
    z.token()                                  # one login before the parallel reads
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(person, users))
    print(f"Period data read in {time.time() - t0:.0f} s")
    return {u["id"]: r for u, r in zip(users, res)}


def review(act, uid, fr, month, pending_now, overdue_now):
    """Facts for the termination letter: every line is a real number, and a comparison is only made where the person was
    really behind the rest of the team. Returns {me, team, mistakes[], verdict}."""
    me = act[uid]
    rest = [v for k, v in act.items() if k != uid and v["present"]]
    avg = lambda k: round(sum(v[k] for v in rest) / len(rest), 1) if rest else None
    team = {k: avg(k) for k in ("calls_pd", "notes_pd", "hours_pd")}
    if me["forms"] is not None:
        team["forms"] = avg("forms")
    s = lambda n: "" if n == 1 else "s"
    mis = [f'<b>The retainment target was not completed.</b> {fr["done"]} of {fr["target"]} clients retained by {fr["deadline_label"]} – {fr["short"]} short.']
    if fr["zero_days"]:
        mis.append(f'<b>No client was retained on {fr["zero_days"]} of {fr["work_days"]} working days.</b>')
    if month and month["pending"]:
        mis.append(f'<b>Many leads are still open.</b> In {month["month"]} you received {month["received"]} leads: {month["clients"]} became clients, '
                   f'{month["cold"]} were marked cold and {month["pending"]} are still pending with you.')
    if pending_now:
        mis.append(f'<b>{pending_now} lead{s(pending_now)} still {"has" if pending_now == 1 else "have"} no call and no note.</b> Every lead must be contacted within 24 hours.')
    if overdue_now:
        mis.append(f'<b>{overdue_now} task{s(overdue_now)} or scheduled call{s(overdue_now)} {"is" if overdue_now == 1 else "are"} overdue.</b>')
    low = []
    for k, what, unit in (("calls_pd", "calls", "calls per day"), ("notes_pd", "notes", "notes per day"), ("hours_pd", "time in CRM", "hours per day with CRM work")):
        if team[k] and me[k] < 0.85 * team[k]:
            low.append(what)
            mis.append(f'<b>{"Less" if k == "hours_pd" else "Fewer"} {what} than the team.</b> You: {me[k]} {unit}. Rest of the team: {team[k]}.')
    if fr.get("conv") is not None and fr.get("team_conv") is not None and fr["conv"] < fr["team_conv"]:
        mis.append(f'<b>Fewer leads became retained clients.</b> {fr["conv"]}% of your leads became retained clients; for colleagues who achieved the target it was {fr["team_conv"]}%.')
    if me["no_activity"]:
        mis.append(f'<b>No work was saved in CRM on {me["no_activity"]} day{s(me["no_activity"])}</b> when you were present.')
    if me["missing"]:
        mis.append(f'<b>Check-in or check-out was missing on {me["missing"]} day{s(me["missing"])}.</b>')
    if len(low) >= 2:
        verdict = ("<b>You did not give enough time and activity to your work.</b> In this period your " + " and ".join([", ".join(low[:-1]), low[-1]])
                   + " were clearly below the rest of the team.")
    elif low:
        verdict = f"<b>Your {low[0]} {'was' if low[0].startswith('time') else 'were'} clearly below the rest of the team</b>, and the target was not completed."
    else:
        verdict = ("<b>Your activity was close to the level of the team, but it did not bring the result.</b> "
                   "The leads did not turn into enough retained clients.")
    if low:
        txt = "Calls, notes and time in CRM" if len(low) == 3 else " and ".join(low)
        about = txt[0].upper() + txt[1:] + (" was" if low == ["time in CRM"] else " were") + " clearly below the rest of the team."
    else:
        about = "The activity was close to the level of the team, but it did not bring enough retained clients."
    return {"me": me, "team": team, "mistakes": mis, "verdict": verdict, "about": about, "low": low}
