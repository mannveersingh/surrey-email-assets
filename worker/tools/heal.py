"""Self-heal + watchdog for the GitHub email jobs (Mannveer, 11 Dec 2026: "everything automated, without human
intervention – if any error comes, correct it or heal it with Kiro, and make sure GitHub Actions keeps working").

Used by .github/workflows/self-heal.yml. Sub-commands:
  collect --run ID   read a FAILED run of backup-emails.yml / copy-to-mannveer.yml; decide what kind of failure it is
                     (transient = network / Zoho / GitHub hiccup, code = Python error in worker/src, other) and how to
                     start the same job again. Writes $HEAL_DIR/collect.json and GitHub step outputs.
  fix                ask Kiro (Claude) for a SMALL code fix as exact text replacements, then apply them ONLY if they
                     pass the safety rules below. Kiro gets the error + code, never a secret and never shell access.
  redispatch         start the same email job again (the Sent-folder + sent-log checks stop double emails).
  notify --result X  email a short report ONLY to Mannveer (settings test_to).
  watchdog           (hourly, started by Supabase pg_cron) if a send slot passed and no successful run exists, start
                     it; keep the workflows switched on (GitHub switches off workflows after 60 days with no commits);
                     warn Mannveer once a day if Supabase can no longer start GitHub (token expired).

SAFETY (hard rules of AGENTS.md – the AI can never change these):
  * only worker/src/*.py may change (not state.py, not settings, not workflows), at most 3 edits / 40 lines;
  * an edit is refused if it touches test mode, recipients, sending, the Sent-folder / sent-log checks, the
    --dry / --copy / --window switches, warning levels, grace or pauses, or Supabase writes;
  * an edit is refused if it adds shell commands, eval/exec, environment reads, new web addresses, file deletes or
    silent "pass" statements;
  * the fixed code must compile, build every template preview and finish a LIVE DRY RUN of the failed job
    (nothing sent) before it is pushed. Otherwise nothing is pushed and Mannveer gets the report;
  * per day: at most 2 automatic re-runs per job and 1 fix attempt per error (worker_state heal_log.json);
  * nothing private is printed (public Actions log): no log text, no Kiro text, no names.
"""
import argparse, hashlib, html, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "worker", "src")
sys.path.insert(0, SRC)
REPO = os.environ.get("GITHUB_REPOSITORY", "mannveersingh/surrey-email-assets")
HEAL_DIR = os.environ.get("HEAL_DIR", "/tmp/heal")
WF_BACKUP, WF_COPY = "backup-emails.yml", "copy-to-mannveer.yml"

# Send slots (local time of the FIRST slot = Claude's old time, now GitHub's main time) and the --window hours.
SLOTS = {
    "preview":      ("india",  "07:00", (7, 9),   "mon-sat"),
    "india-staff":  ("india",  "09:30", (9, 13),  "mon-sat"),
    "india-result": ("india",  "11:30", (11, 14), "mon-sat"),   # only on a result day (settings result_day, runbook 12.9)
    "india-3pm":    ("india",  "15:00", (15, 18), "mon-sat"),
    "canada-staff": ("canada", "09:30", (9, 13),  "mon-sat"),
    "canada-3pm":   ("canada", "15:00", (15, 18), "mon-sat"),
    "boss":         ("canada", "18:00", (18, 22), "mon-sat"),
    "filing":       ("india",  "10:00", (9, 13),  "mon-sat"),   # filing officers + Charan team report (14 Dec)
    "filing-4pm":   ("india",  "16:00", (15, 18), "mon-sat"),
    "filing-evening": ("india", "17:50", (17, 19), "mon-sat"),
    "marketing":    ("india",  "09:31", (9, 13),  "mon-sat"),   # marketing team lead report (17 Dec)
}
SCHEDULE_JOB = {  # GitHub fallback cron lines of backup-emails.yml -> job
    "15 2 * * 1-6": "preview", "0 5 * * 1-6": "india-staff", "0 6 * * 1-6": "india-staff",
    "15 10 * * 1-6": "india-3pm", "30 17 * * 1-6": "canada-staff", "30 18 * * 1-6": "canada-staff",
    "0 23 * * 1-6": "canada-3pm", "30 2 * * 0,2-6": "boss", "30 3 * * 0,2-6": "boss"}
COPY_SCHEDULE = {"5 4 * * 1-6": "india-staff", "35 9 * * 1-6": "india-3pm", "35 16 * * 1-6": "canada-staff",
                 "5 22 * * 1-6": "canada-3pm", "5 1 * * 0,2-6": "boss"}

TRANSIENT = re.compile(
    r"Read timed out|ConnectTimeout|ConnectionError|Connection reset|Connection aborted|Max retries exceeded|"
    r"RemoteDisconnected|Temporary failure in name resolution|Could not resolve host|timed out|ECONNRESET|"
    r"\b50[0234]\b|Service Unavailable|Bad Gateway|Gateway Time-?out|TOO_MANY_REQUESTS|rate limit|"
    r"INTERNAL_ERROR|ProxyError|SSLError|ChunkedEncodingError|IncompleteRead|"
    r"The runner has received a shutdown signal|lost communication with the server|"
    r"ERROR: Could not install packages|No matching distribution", re.I)
NEEDS_HUMAN = re.compile(r"invalid_client|invalid_code|refresh token|INVALID_TOKEN|OAUTH|Bad credentials|"
                         r"Resource not accessible by integration|401 Client Error", re.I)

# ---------- safety rules for AI edits ----------
ALLOWED = re.compile(r"^worker/src/(?!state\.py$)[A-Za-z0-9_]+\.py$")
PROTECTED = ["test_mode", "TEST_MODE", "test_to", "draft_to_mannveer", "already_sent", "mark_sent", "already_in_sent",
             "sent_since", "args.dry", "args.copy", "args.force", "getattr(args", "--window", "window", "terminat", "result_day", "boss_to",
             ".send(", "level", "warning_pause", "grace", "relief", "S.save(", "S.load(", "requests.post",
             "requests.put", "requests.patch", "requests.delete", "_sb(", "app_secrets", "strike", "deadline_warned",
             "apply_warning", "cfg[\"cc", "ludhiana_staff_cc", "branch_report_cc", "to=", "cc="]
FORBIDDEN_NEW = re.compile(r"\bsubprocess\b|\bos\.system\b|\bos\.popen\b|\beval\(|\bexec\(|__import__|os\.environ|"
                           r"getenv|https?://|\bsocket\b|shutil\.rmtree|os\.remove|os\.unlink|\.unlink\(|"
                           r"open\([^)]*['\"][wa]|^\s*pass\s*$|except[^:]*:\s*pass", re.M)
MAX_EDITS, MAX_LINES = 3, 40


def out(**kv):
    """GitHub step outputs."""
    p = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        if p:
            with open(p, "a") as f:
                f.write(f"{k}={v}\n")
        else:
            print(f"[output] {k}={v}")


def gh(path, method="GET", body=None):
    import requests
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    r = requests.request(method, f"https://api.github.com/repos/{REPO}/{path}", json=body, timeout=30,
                         headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                                  "X-GitHub-Api-Version": "2022-11-28"})
    if r.status_code >= 400:
        raise RuntimeError(f"GitHub API {method} {path.split('?')[0]} -> {r.status_code}")
    return r.json() if r.text.strip() else {}


def gh_log(run_id):
    """Text of the failed steps of a run (gh CLI). Never printed."""
    try:
        r = subprocess.run(["gh", "run", "view", str(run_id), "--repo", REPO, "--log-failed"],
                           capture_output=True, text=True, timeout=120)
        txt = r.stdout or ""
    except Exception:
        txt = ""
    lines = [re.sub(r"^[^\t]*\t[^\t]*\t\S+Z ", "", x) for x in txt.splitlines()]
    return "\n".join(lines[-220:])


# ---------- heal log (private, Supabase worker_state) ----------
def hlog_load():
    try:
        import state as S
        return S.load("heal_log.json", {}) or {}
    except Exception:
        return {}


def hlog_bump(key, n=1):
    try:
        import state as S
        h = S.load("heal_log.json", {}) or {}
        day = datetime.now(timezone.utc).date().isoformat()
        h.setdefault(day, {})[key] = h.get(day, {}).get(key, 0) + n
        for d in sorted(h)[:-7]:
            h.pop(d, None)
        S.save("heal_log.json", h)
    except Exception as e:
        print("Heal log not saved:", type(e).__name__)


def hlog_get(key):
    day = datetime.now(timezone.utc).date().isoformat()
    return hlog_load().get(day, {}).get(key, 0)


# ---------- collect ----------
def job_of(run):
    """(workflow file, inputs to start the same job again, dry-run command) from a run's name (run-name)."""
    wf = os.path.basename(run.get("path", "")) or ""
    t = run.get("display_title") or run.get("name") or ""
    if wf == WF_BACKUP:
        m = re.match(r"schedule (.+)$", t)
        job = SCHEDULE_JOB.get(m.group(1).strip()) if m else (t if t in SLOTS else None)
        if job:
            dry = {"preview": "preview --dry", "india-staff": "staff --office india --dry",
                   "india-result": "staff --office india --dry --phase final",
                   "india-3pm": "reminder --office india --dry", "canada-staff": "staff --office canada --dry",
                   "canada-3pm": "reminder --office canada --dry", "boss": "boss --dry",
                   "filing": "filing --office india --dry", "filing-4pm": "filing4pm --office india --dry",
                   "filing-evening": "filingevening --office india --dry", "marketing": "marketing --office india --dry"}[job]
            return wf, {"job": job}, dry, job
        m = re.match(r"manual (\w+) (\w+) day=(\S*) dry=(\w+)", t)
        if m and "test=true" in t:
            return wf, None, None, "manual-test"        # never start a TEST run again as a real one
        if m:
            mode, office, day, dry = m.groups()
            cmd = f"{mode} --office {office}" + (f" --day {day}" if day else "") + " --dry"
            return wf, {"mode": mode, "office": office, "day": day, "dry": dry}, cmd, f"manual-{mode}-{office}"
    if wf == WF_COPY:
        m = re.match(r"schedule (.+)$", t)
        what = COPY_SCHEDULE.get(m.group(1).strip()) if m else None
        m2 = re.match(r"copy (\S+) timed=(\w+)", t)
        if m2 and m2.group(2) == "true":
            what = m2.group(1)
        if what:   # only timed copies are started again (a manual copy run uses --force and would send twice)
            dry = {"india-staff": "staff --office india --dry", "india-3pm": "reminder --office india --dry",
                   "canada-staff": "staff --office canada --dry", "canada-3pm": "reminder --office canada --dry",
                   "boss": "boss --dry"}.get(what)
            return wf, {"what": what, "timed": "true"}, dry, "copy-" + what
    return wf, None, None, "unknown"


def exc_line(text):
    """The Python exception line of the last traceback ('KeyError: ...'), else the last meaningful log line."""
    if "Traceback (most recent call last)" in text:
        tail = text[text.rfind("Traceback (most recent call last)"):].splitlines()
        for l in tail[1:]:
            if re.match(r"^[A-Za-z_][\w.]*(Error|Exception|Exit|Interrupt|Warning)\b", l.strip()):
                return l.strip()
    lines = [l.strip() for l in text.splitlines() if l.strip() and "Process completed with exit code" not in l]
    return lines[-1] if lines else ""


def classify(text):
    files = re.findall(r'File "[^"]*/(worker/(?:src|tools)/[A-Za-z0-9_]+\.py)", line (\d+)', text)
    ex = exc_line(text)
    if NEEDS_HUMAN.search(ex) or NEEDS_HUMAN.search(text[-3000:]):
        return "human", files
    if files and "Traceback (most recent call last)" in text:
        if TRANSIENT.search(ex) or re.match(r"(requests|urllib3|http\.client)\.", ex):
            return "transient", files
        return "code", files
    if TRANSIENT.search(text):
        return "transient", files
    return "other", files


def cmd_collect(a):
    os.makedirs(HEAL_DIR, exist_ok=True)
    run = gh(f"actions/runs/{a.run}")
    wf, inputs, dry, key = job_of(run)
    text = gh_log(a.run)
    kind, files = classify(text)
    sig = hashlib.sha1(re.sub(r"\d+", "#", exc_line(text)).encode()).hexdigest()[:10]
    info = {"run_id": a.run, "run_url": run.get("html_url"), "workflow": wf, "title": run.get("display_title"),
            "inputs": inputs, "dry_cmd": dry, "key": key, "kind": kind, "files": files, "sig": sig,
            "attempt": run.get("run_attempt", 1), "event": run.get("event"), "log": text}
    json.dump(info, open(os.path.join(HEAL_DIR, "collect.json"), "w"))
    reruns = hlog_get("rerun:" + key)
    fixes = hlog_get("fix:" + sig)
    can_rerun = bool(inputs) and reruns < 2
    can_fix = kind == "code" and fixes < 1 and hlog_get("fixes") < 3 and bool(dry)
    print(f"Failed run {a.run}: workflow {wf}, job {key}, kind {kind}, re-runs today {reruns}, can fix {can_fix}")
    out(kind=kind, key=key, can_rerun=str(can_rerun).lower(), can_fix=str(can_fix).lower(), dry_cmd=dry or "",
        workflow=wf, sig=sig)


# ---------- fix ----------
FIX_PROMPT = """You are fixing a production bug in the Surrey Immigration daily email worker (Python 3.12).
A GitHub Actions run failed. Below are the error log and the code around every line in the traceback.
Find the real cause and return the SMALLEST safe fix as exact text replacements.

Return ONLY JSON:
{"diagnosis": "one or two plain sentences: what broke and why", "confident": true|false,
 "edits": [{"file": "worker/src/<name>.py", "old": "<exact text copied from the code, unique in that file>",
            "new": "<replacement>"}]}

RULES (a fix that breaks one is thrown away):
- Only files under worker/src/ (never state.py). At most 3 edits, at most 40 changed lines in total.
- Keep behaviour and numbers exactly as intended; fix only the crash (e.g. a missing key -> .get(), None -> default,
  wrong type, empty list, a renamed field).
- Never touch: test mode, recipients / CC, sending, the Sent-folder or sent-log checks, --dry / --copy / --window /
  --force, warning levels, grace, pauses, saving state, Supabase or Zoho writes. Zoho is READ-ONLY.
- Never add: subprocess, os.system, eval, exec, environment variables, web addresses, file writes or deletes, or
  "pass" / "except: pass" that hides an error. If an item cannot be built, print a short message without names.
- If the failure is not a code bug (network, Zoho down, expired login) return "edits": [] and "confident": false.
- "old" must be copied exactly (same spaces) from the code shown, and be unique in its file.

ERROR LOG (last lines):
"""


def code_context(files, maxlen=60000):
    seen, parts = set(), []
    for f, ln in reversed(files):           # deepest frame first
        if not f.startswith("worker/src/"):
            continue
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        L = open(p).read().splitlines()
        n = int(ln)
        lo, hi = max(0, n - 70), min(len(L), n + 40)
        if (f, lo // 50) in seen:
            continue
        seen.add((f, lo // 50))
        parts.append(f"=== {f} lines {lo + 1}-{hi} (error line {n}) ===\n" + "\n".join(L[lo:hi]))
        if sum(len(x) for x in parts) > maxlen:
            break
    return "\n\n".join(parts)[:maxlen]


def check_edit(e, texts):
    f, old, new = e.get("file", ""), e.get("old", ""), e.get("new", "")
    if not ALLOWED.match(f):
        return f"file not allowed ({f})"
    if not isinstance(old, str) or not isinstance(new, str) or not old.strip() or old == new:
        return "empty edit"
    src = texts.setdefault(f, open(os.path.join(ROOT, f)).read())
    if src.count(old) != 1:
        return "old text not found exactly once"
    for w in PROTECTED:
        if w in old or w in new:
            return f"touches a protected part ({w})"
    added = "\n".join(l for l in new.splitlines() if l not in old.splitlines())
    m = FORBIDDEN_NEW.search(added)
    if m:
        return f"adds a forbidden statement ({m.group(0).strip()[:30]})"
    return None


def cmd_fix(a):
    info = json.load(open(os.path.join(HEAL_DIR, "collect.json")))
    res = {"changed": False, "diagnosis": "", "refused": [], "files": []}
    try:
        import yaml, writer as W
        cfg = yaml.safe_load(open(os.path.join(ROOT, "worker", "config", "settings.yaml")))
        prompt = FIX_PROMPT + info["log"][-12000:] + "\n\nCODE:\n" + code_context(info["files"])
        ai, used = W._kiro(prompt, (cfg.get("writer") or {}).get("kiro_model"), 300)
        res["diagnosis"] = str(ai.get("diagnosis", ""))[:600]
        edits = ai.get("edits") or []
        if not isinstance(edits, list) or len(edits) > MAX_EDITS:
            res["refused"].append("too many edits"); edits = []
        texts, ok = {}, []
        for e in edits:
            why = check_edit(e, texts) if isinstance(e, dict) else "bad edit"
            if why:
                res["refused"].append(why)
            else:
                ok.append(e)
        changed = sum(max(len(e["old"].splitlines()), len(e["new"].splitlines())) for e in ok)
        if res["refused"] or not ok or changed > MAX_LINES or not ai.get("confident", False):
            if changed > MAX_LINES:
                res["refused"].append("fix too big")
            print(f"Kiro fix not used ({'; '.join(res['refused']) or 'no confident fix'})")
        else:
            for e in ok:
                texts[e["file"]] = texts[e["file"]].replace(e["old"], e["new"], 1)
            for f in {e["file"] for e in ok}:
                open(os.path.join(ROOT, f), "w").write(texts[f])
            res.update(changed=True, files=sorted({e["file"] for e in ok}))
            print(f"Kiro ({used}) fix applied to {', '.join(res['files'])} – now checking it")
    except Exception as ex:
        print("Kiro fix failed:", type(ex).__name__)
    hlog_bump("fix:" + info["sig"]); hlog_bump("fixes")
    json.dump(res, open(os.path.join(HEAL_DIR, "fix.json"), "w"))
    out(changed=str(res["changed"]).lower())


# ---------- re-dispatch ----------
def cmd_redispatch(a):
    info = json.load(open(os.path.join(HEAL_DIR, "collect.json")))
    if not info.get("inputs"):
        print("Nothing to start again"); return
    gh(f"actions/workflows/{info['workflow']}/dispatches", "POST", {"ref": "main", "inputs": info["inputs"]})
    hlog_bump("rerun:" + info["key"])
    print(f"Started {info['workflow']} again for {info['key']}")


# ---------- notify ----------
def mail_mannveer(subject, rows, intro):
    import yaml
    import email_engine as EE
    from zoho import Zoho
    cfg = yaml.safe_load(open(os.path.join(ROOT, "worker", "config", "settings.yaml")))
    body = EE.section(f'<p style="margin:0 0 12px;">{intro}</p>' + "".join(
        f'<div style="margin:0 0 10px;"><b style="color:#8A0F17;">{html.escape(k)}</b><br>{v}</div>' for k, v in rows))
    page = EE.shell("Self-heal – GitHub email jobs", html.escape(subject), body)
    Zoho(cfg).send(cfg["test_to"], "🛠️ " + subject, page, None)   # ONLY Mannveer
    print("Report emailed to Mannveer")


def cmd_notify(a):
    info = json.load(open(os.path.join(HEAL_DIR, "collect.json")))
    fix = {}
    if os.path.exists(os.path.join(HEAL_DIR, "fix.json")):
        fix = json.load(open(os.path.join(HEAL_DIR, "fix.json")))
    diff = ""
    if a.result == "fixed":
        try:
            diff = subprocess.run(["git", "-C", ROOT, "show", "--stat", "--patch", "HEAD", "--", "worker/src"],
                                  capture_output=True, text=True, timeout=30).stdout[:6000]
        except Exception:
            pass
    res_text = {
        "fixed": "✅ Kiro fixed the code, the fix passed every safety check and a live dry run, it was pushed, and the job was started again.",
        "rerun": "🔁 It looked like a temporary problem (network / Zoho / GitHub). The job was started again – no code was changed.",
        "fix_failed": "⚠️ Kiro's fix did not pass the safety checks or the dry run, so NOTHING was changed. The job was started again once; if it fails again it needs a look.",
        "human": "🔑 This needs you: a login / token problem (Zoho or GitHub). No AI can renew a password or token.",
        "gave_up": "⛔ Re-run limit reached for today (2 per job). Nothing more is done automatically today.",
    }.get(a.result, a.result)
    when = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y %I:%M %p IST")
    rows = [("What happened", html.escape(res_text)),
            ("Failed job", f'{html.escape(info.get("key", ""))} · <a href="{html.escape(info.get("run_url") or "")}">open the failed run</a>'),
            ("Type of error", html.escape(info.get("kind", ""))),
            ("Error", f'<code style="font-size:12px;">{html.escape(exc_line(info.get("log") or "")[:300] or "–")}</code>')]
    if fix.get("diagnosis"):
        rows.append(("Kiro's diagnosis", html.escape(fix["diagnosis"])))
    if fix.get("refused"):
        rows.append(("Why the fix was refused", html.escape("; ".join(fix["refused"]))))
    if diff:
        rows.append(("The change (also in GitHub history)", f'<pre style="font-size:11px;white-space:pre-wrap;background:#F7F7F7;padding:8px;border-radius:6px;">{html.escape(diff)}</pre>'))
    try:
        mail_mannveer(f"{info.get('key', 'job')} – {a.result.replace('_', ' ')} – {when}", rows,
                      "The GitHub email system found a failed job and handled it automatically.")
    except Exception as e:
        print("Report not emailed:", type(e).__name__)


# ---------- watchdog ----------
def cmd_watchdog(a):
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "worker", "config", "settings.yaml")))
    # 1. keep every workflow switched on (GitHub disables workflows after 60 days without commits)
    for wf in (WF_BACKUP, WF_COPY, "self-heal.yml"):
        try:
            gh(f"actions/workflows/{wf}/enable", "PUT")
        except Exception as e:
            print(f"Could not keep {wf} switched on: {e}")
    # 2. a send slot that passed without a successful run -> start it (sends only what is missing)
    now = datetime.now(timezone.utc)
    since = (now - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    runs = gh(f"actions/workflows/{WF_BACKUP}/runs?per_page=100&created=%3E%3D{since}").get("workflow_runs", [])
    started = 0
    for job, (office, hhmm, (lo, hi), days) in SLOTS.items():
        tz = ZoneInfo(cfg["offices"][office]["tz"])
        loc = now.astimezone(tz)
        if loc.weekday() == 6 or loc.date().isoformat() in cfg["offices"][office].get("holidays", []):
            continue
        if job == "india-result" and loc.date().isoformat() not in (cfg.get("result_day") or {}):
            continue
        h, m = map(int, hhmm.split(":"))
        slot = loc.replace(hour=h, minute=m, second=0, microsecond=0)
        if not (slot + timedelta(minutes=40) <= loc and loc.hour <= hi - 1):
            continue                                   # too early, or too late to send today (window)
        good = busy = False
        for r in runs:
            t = r.get("display_title") or ""
            mm = re.match(r"schedule (.+)$", t)
            rj = SCHEDULE_JOB.get(mm.group(1).strip()) if mm else t
            c = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).astimezone(tz)
            if t.startswith("Backup emails") and abs((c - slot).total_seconds()) < 1200:
                rj = job                               # run from before run-names existed, started at this slot
            if rj != job:
                continue
            if c.date() != loc.date() or not (lo <= c.hour <= hi) or c < slot - timedelta(minutes=10):
                continue
            if r["status"] != "completed":
                busy = True
            elif r.get("conclusion") == "success":
                good = True
        if good or busy:
            continue
        if hlog_get("watchdog:" + job) >= 2:
            print(f"{job}: no successful run, but the watchdog already started it twice today")
            continue
        gh(f"actions/workflows/{WF_BACKUP}/dispatches", "POST", {"ref": "main", "inputs": {"job": job}})
        hlog_bump("watchdog:" + job); started += 1
        print(f"{job}: no successful run after its {hhmm} slot – started it now")
    # 3. can Supabase still start GitHub? (401/403/404 = token expired or wrong) -> tell Mannveer once a day
    try:
        import requests
        url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if url and key:
            h = {"apikey": key, **({} if key.startswith("sb_") else {"Authorization": f"Bearer {key}"})}
            rows = requests.get(url.rstrip("/") + "/rest/v1/email_trigger_status", headers=h,
                                params={"select": "status_code,created"}, timeout=30).json()
            bad = [r for r in rows if isinstance(r, dict) and r.get("status_code") in (401, 403, 404)]
            if bad and hlog_get("token-alert") < 1:
                hlog_bump("token-alert")
                mail_mannveer("GitHub token problem – emails cannot start on time", [
                    ("What happened", f"Supabase got HTTP {bad[0]['status_code']} from GitHub when starting an email job."),
                    ("What to do", "Make a new fine-grained GitHub token (repo surrey-email-assets, Actions: read and write, "
                                   "1 year) and save it in Supabase app_secrets as github_dispatch_token – see supabase/email_triggers.sql. "
                                   "Until then GitHub's own (late) schedule and this watchdog still try to send.")],
                    "The hourly watchdog found a problem it cannot fix by itself.")
    except Exception as e:
        print("Token check skipped:", type(e).__name__)
    print(f"Watchdog done – {started} job(s) started")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["collect", "fix", "redispatch", "notify", "watchdog"])
    ap.add_argument("--run"); ap.add_argument("--result", default="")
    a = ap.parse_args()
    {"collect": cmd_collect, "fix": cmd_fix, "redispatch": cmd_redispatch, "notify": cmd_notify,
     "watchdog": cmd_watchdog}[a.cmd](a)
