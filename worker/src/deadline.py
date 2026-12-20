"""Deadline targets (dashboard Targets tab, kind = 'deadline') – result day and new-target launch. Runbook 12.8.

For one office and one report day this works out, per person:
  final – a deadline whose result is due in THIS email: report day <= deadline < send date
          (10 Dec deadline -> 11 Dec email; 20 Dec (Sunday) deadline -> Monday 21 Dec email).
          cat = "achieved"  retained >= target
                "pending"   not yet, but unconfirmed deals with Initial Payment Request ticked would cover the gap
                            -> ask the accounts department + branch manager to confirm the payment
                "missed"    even with those requests the target is not reached -> warning (+1 level, run.py)
  next  – the running deadline target (shown from the email sent on its start date up to the deadline).
          new = True in the first email that shows it (start date > report day) -> "NEW TARGET" announcement.
Every number comes from live Zoho queries in this run (read-only).
"""
import math
from datetime import date, datetime, timedelta, time as dtime
from zoneinfo import ZoneInfo

import data as D
import targets as T

REQUEST_LOOKBACK_DAYS = 30      # payment requests on deals created up to 30 days before the deadline start count


def nice(d):
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} {d.strftime('%B')} {d.year}"


def is_work(cfg, office, d):
    return d.weekday() != 6 and d.isoformat() not in cfg["offices"][office].get("holidays", [])


def work_days(cfg, office, a, b):
    """Working days (Mon–Sat, no office holidays) from a to b inclusive."""
    out, d = [], a
    while d <= b:
        if is_work(cfg, office, d):
            out.append(d)
        d += timedelta(days=1)
    return out


def send_date(cfg, office, day):
    """The date the 9:30 email for this report day goes out (next working day; Saturday -> Monday)."""
    d = date.fromisoformat(day) + timedelta(days=1)
    while not is_work(cfg, office, d):
        d += timedelta(days=1)
    return d


def results(z, cfg, office, day, users):
    """{user_id: {"final": {...} | None, "next": {...} | None}}. Empty dict when no deadline concerns this email."""
    ids = {u["id"] for u in users}
    rows = [r for r in T.deadlines(cfg) if r["staff_id"] in ids]
    send = send_date(cfg, office, day).isoformat()
    fin = [r for r in rows if day <= r["end"] < send]
    run = [r for r in rows if r["end"] >= send and r["start"] <= send]
    if not fin and not run:
        return {}
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    lo = min(r["start"] for r in fin + run)
    until = cfg.get("_result_until") or ""        # result day (12.9): payments confirmed that morning still count
    hi = max([r["end"] for r in fin] + [day] + ([until] if fin else []))
    deals = z.coql(f"select Deal_Name, Counselor_Owner, Date_Confirmation from Deals where "
                   f"(Date_Confirmation between '{lo}' and '{hi}' and Initial_Payment_Confirmation = 'Yes')")
    owner = lambda x: (x.get("Counselor_Owner") or {}).get("id")
    reqs = []
    if fin:
        since = date.fromisoformat(min(r["start"] for r in fin)) - timedelta(days=REQUEST_LOOKBACK_DAYS)
        reqs = payment_requests(z, cfg, office, since)
    out = {u: {"final": None, "next": None} for u in ids}
    now = datetime.now(tz)
    conv_cache = {}
    for r in fin:
        uid, start, end = r["staff_id"], date.fromisoformat(r["start"]), date.fromisoformat(r["end"])
        mine = [x for x in deals if owner(x) == uid and r["start"] <= x["Date_Confirmation"] <= max(r["end"], until)]
        done, tgt = len(mine), r["target"]
        short = max(0, tgt - done)
        my_req = [{"name": x.get("Deal_Name") or "Deal", "id": x["id"],
                   "status": x.get("Initial_Payment_Confirmation") or "Not checked yet",
                   "reason": x.get("Reason_of_loss") if x.get("Reason_of_loss") not in (None, "None", "-None-") else ""}
                  for x in reqs if owner(x) == uid]
        cat = "achieved" if short == 0 else ("pending" if my_req and len(my_req) >= short else "missed")
        # what happened in the period (for "why" and the branch manager guide)
        A = D.iso(datetime.combine(start, dtime(0), tz))
        B = D.iso(min(datetime.combine(end, dtime(23, 59, 59), tz), now))
        if (A, B) not in conv_cache:
            conv_cache[(A, B)] = D.converted_leads(z, A, B)
        leads = z.coql(f"select Created_Time from Leads where (Owner = '{uid}' and Created_Time between '{A}' and '{B}')")
        leads = len(leads) + sum(1 for x in conv_cache[(A, B)] if (x.get("Owner") or {}).get("id") == uid)
        calls = z.coql(f"select Call_Duration, Call_Type, Outgoing_Call_Status from Calls where (Owner = '{uid}' and Call_Start_Time between '{A}' and '{B}')")
        calls = sum(1 for c in calls if c.get("Call_Duration") and c.get("Call_Type") != "Missed" and c.get("Outgoing_Call_Status") != "Cancelled")
        wd = work_days(cfg, office, start, min(end, now.date()))
        by_day = {}
        for x in mine:
            by_day[x["Date_Confirmation"]] = by_day.get(x["Date_Confirmation"], 0) + 1
        zero = sum(1 for d in wd if not by_day.get(d.isoformat()))
        out[uid]["final"] = {"uid": uid, "target": tgt, "done": done, "short": short, "cat": cat, "requests": my_req,
                             "start": r["start"], "end": r["end"], "start_label": nice(start), "deadline_label": nice(end),
                             "leads": leads, "calls": calls, "work_days": len(wd), "zero_days": zero,
                             "conv": round(100 * done / leads) if leads else None,
                             "calls_per_day": round(calls / len(wd), 1) if wd else 0}
    # team comparison: how the people who achieved it worked (only real numbers of this run)
    for key in {(r["start"], r["end"]) for r in fin}:
        grp = [v["final"] for v in out.values() if v["final"] and (v["final"]["start"], v["final"]["end"]) == key]
        ach = [g for g in grp if g["cat"] == "achieved"]
        al, ad, ac, aw = (sum(g["leads"] for g in ach), sum(g["done"] for g in ach), sum(g["calls"] for g in ach), sum(g["work_days"] for g in ach))
        for g in grp:
            g["team_conv"] = round(100 * ad / al) if ach and al else None
            g["team_calls_per_day"] = round(ac / aw, 1) if ach and aw else None
    sd = date.fromisoformat(send)
    for r in run:
        uid = r["staff_id"]
        prev = out[uid]["next"]
        if prev and prev["end"] <= r["end"]:
            continue                                   # several running -> the earliest deadline
        end = date.fromisoformat(r["end"])
        done = sum(1 for x in deals if owner(x) == uid and r["start"] <= x["Date_Confirmation"] <= day)
        days = work_days(cfg, office, sd, end)
        need = max(0, r["target"] - done)
        out[uid]["next"] = {"target": r["target"], "done": done, "need": need, "days_left": len(days),
                            "per_day": math.ceil(need / len(days)) if days and need else need,
                            "deadline_label": nice(end), "start_label": nice(r["start"]), "end": r["end"], "start": r["start"],
                            "final": False, "new": r["start"] > day,
                            "days": [{"d": d.strftime("%a"), "n": d.strftime("%d %b")} for d in days[:12]]}
    return {k: v for k, v in out.items() if v["final"] or v["next"]}


_REQ = {}

def payment_requests(z, cfg, office, since):
    """Deals with Initial Payment Request ticked but Initial_Payment_Confirmation not 'Yes', created on/after `since`
    (a date). Read-only. Cached per run. [] if the query fails."""
    tz = ZoneInfo(cfg["offices"][office]["tz"])
    key = (office, str(since))
    if key not in _REQ:
        try:
            q = ("select Deal_Name, Counselor_Owner, Initial_Payment_Confirmation, Reason_of_loss, Created_Time from Deals where "
                 f"(Initial_Payment_Request = true and Created_Time >= '{D.iso(datetime.combine(since, dtime(0), tz))}')")
            _REQ[key] = [x for x in z.coql(q) if x.get("Initial_Payment_Confirmation") != "Yes"]
            print(f"Payment requests waiting for confirmation: {len(_REQ[key])}")
        except Exception as e:
            print("Payment requests skipped (query failed):", str(e)[:200]); _REQ[key] = []
    return _REQ[key]


def clear_warnings(state, fr):
    """Mannveer, 21 Dec 2026: a person who ACHIEVES the deadline target loses every warning (level 0), once per deadline.
    Returns the level that was removed (0 = nothing to remove or already done)."""
    key = f'{fr["start"]}..{fr["end"]}'
    done = state.setdefault("deadline_cleared", [])
    if key in done:
        return 0
    old = state.get("level", 0)
    state.update(level=0, reminded=False, clean_days=0)
    done.append(key)
    del done[:-12]
    return old


def apply_warning(cfg, state, fr):
    """Runbook 12.8: a missed deadline target adds ONE warning level (once per deadline, safe to run twice).
    Returns the new level, or None when no warning applies."""
    if not fr or fr["cat"] != "missed" or not (cfg.get("rules") or {}).get("deadline_miss_warning", True):
        return None
    key = f'{fr["start"]}..{fr["end"]}'
    done = state.setdefault("deadline_warned", [])
    if key not in done:
        state["level"] = min(5, state.get("level", 0) + 1)
        state.update(reminded=True, clean_days=0)
        done.append(key)
        del done[:-12]
    return state["level"]
