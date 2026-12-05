"""Shared state (strike log, 3 PM log, sent log, staff dates).

Kept in Supabase table `worker_state` (name -> JSON) so it is NOT in this public repo and is
shared with the Claude.ai runs. If Supabase is not configured, falls back to local files in
worker/state/ (git-ignored), which is only useful for local testing.
"""
import json, os
import requests

ROOT = os.path.join(os.path.dirname(__file__), "..", "state")


def _sb():
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        return None, None
    return url.rstrip("/") + "/rest/v1/worker_state", {
        "apikey": key, **({} if key.startswith("sb_") else {"Authorization": f"Bearer {key}"}), "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal"}


def load(name, default):
    url, h = _sb()
    if url:
        r = requests.get(url, headers=h, params={"select": "data", "name": f"eq.{name}"}, timeout=30)
        r.raise_for_status()
        rows = r.json()
        return rows[0]["data"] if rows else default
    try:
        with open(os.path.join(ROOT, name)) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(name, data):
    data = json.loads(json.dumps(data, default=str))
    url, h = _sb()
    if url:
        r = requests.post(url, headers=h, params={"on_conflict": "name"},
                          json=[{"name": name, "data": data, "updated_by": "github"}], timeout=30)
        r.raise_for_status()
        return
    os.makedirs(ROOT, exist_ok=True)
    with open(os.path.join(ROOT, name), "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)


def already_sent(key):
    return key in load("sent_log.json", {})


def mark_sent(key, info):
    s = load("sent_log.json", {})
    s[key] = info
    if len(s) > 2000:
        s = dict(list(s.items())[-2000:])
    save("sent_log.json", s)
