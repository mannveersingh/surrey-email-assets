"""Retainment targets, set by Mannveer in the dashboard "Targets" tab (s-dashboard-ecru.vercel.app/targets).

Read from Supabase on every run:
  table `targets`            kind 'monthly'  – personal monthly target from start_date until changed (end_date empty)
                             kind 'deadline' – short target: retained between start_date and end_date (the deadline)
  table `branches`           monthly_target  – branch target (ludhiana, karnal, surrey -> surrey_canada here)
Only if Supabase cannot be reached are the old values in worker/config/settings.yaml used (personal_targets,
deadline_target, branch_managers.*.target), so an email never goes out without targets.
"""
import os
from datetime import date, timedelta

import requests

BRANCH = {"ludhiana": "ludhiana", "karnal": "karnal", "surrey": "surrey_canada"}


def _get(table, params):
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        return None
    h = {"apikey": key, **({} if key.startswith("sb_") else {"Authorization": f"Bearer {key}"})}
    r = requests.get(url.rstrip("/") + "/rest/v1/" + table, headers=h, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _yaml_rows(cfg):
    out = [{"kind": "monthly", "staff_id": str(k), "start": "2000-01-01", "end": None, "target": int(v)}
           for k, v in (cfg.get("personal_targets") or {}).items()]
    dt = cfg.get("deadline_target") or {}
    for k, v in (dt.get("targets") or {}).items():
        out.append({"kind": "deadline", "staff_id": str(k), "start": dt["start"], "end": dt["deadline"], "target": int(v)})
    return out


def load(cfg):
    """Once per run: cfg['_targets'] = all target rows; branch targets updated in cfg['branch_managers']."""
    rows = None
    try:
        t = _get("targets", {"select": "kind,staff_id,start_date,end_date,target"})
        if t is not None:
            rows = [{"kind": r["kind"], "staff_id": str(r["staff_id"]), "start": r["start_date"], "end": r["end_date"],
                     "target": int(r["target"])} for r in t]
            for b in _get("branches", {"select": "code,monthly_target"}) or []:
                k = BRANCH.get(b["code"])
                if k in cfg["branch_managers"] and b.get("monthly_target") is not None:
                    cfg["branch_managers"][k]["target"] = int(b["monthly_target"])
            print(f"Targets: {len(rows)} rows from the dashboard Targets tab")
    except Exception as e:
        print("::warning::Targets: dashboard not reachable, using settings.yaml –", type(e).__name__)
    cfg["_targets"] = rows if rows is not None else _yaml_rows(cfg)


def monthly(cfg, day):
    """{staff_id: monthly target} in force on `day` (newest start_date <= day whose end_date is empty or >= day)."""
    best = {}
    for r in cfg.get("_targets", []):
        if r["kind"] == "monthly" and r["start"] <= day and (not r["end"] or r["end"] >= day):
            if r["staff_id"] not in best or r["start"] > best[r["staff_id"]]["start"]:
                best[r["staff_id"]] = r
    return {k: v["target"] for k, v in best.items()}


def use_day(cfg, day):
    """Point the old config key at the targets for this report day (personal_goal() and the branch report read it)."""
    cfg["personal_targets"] = monthly(cfg, day)


def deadline_for(cfg, uid, day):
    """The deadline target to show in the email for this report day: from the email sent on its start date
    (report day = start - 1) up to the deadline itself. Earliest deadline first if there are several."""
    show_from = lambda r: (date.fromisoformat(r["start"]) - timedelta(days=1)).isoformat()
    rows = [r for r in cfg.get("_targets", []) if r["kind"] == "deadline" and r["staff_id"] == uid
            and show_from(r) <= day <= r["end"]]
    return min(rows, key=lambda r: r["end"]) if rows else None


def deadlines(cfg):
    return [r for r in cfg.get("_targets", []) if r["kind"] == "deadline"]


def earliest_start(cfg, day, default):
    """Oldest start date of a deadline that is running or ended in the last 10 days (how far back to read deals)."""
    lim = (date.fromisoformat(day) - timedelta(days=10)).isoformat()
    s = [r["start"] for r in deadlines(cfg) if r["end"] >= lim and r["start"] <= day]
    return min(s + [default])
