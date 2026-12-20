"""Personal writing with Claude through Kiro CLI (headless mode, KIRO_API_KEY).
The AI ONLY writes words. It never decides numbers or warnings. If Kiro fails, fixed text is used."""
import json, os, re, shutil, subprocess

PROMPT = """You are Mannveer Singh (CRM Administration, Surrey Immigration Consultancy – offices in Ludhiana,
Karnal and Surrey BC). Write the personal parts of each counselor's daily CRM email, exactly like a caring but
demanding manager. The numbers, warnings and tables are already in the email – you only write words.

For EACH person in the JSON below return:
- "intro": 2-3 sentences. Start with the most important fact (pending items or "Nothing is pending"), then how
  the day went (calls, notes, leads), then the retainment target / deadline if given. Tone by "mood":
  great/steady = appreciative; support = encouraging with a clear ask; strict = firm and direct, no praise.
- "done": up to 3 short bullets of concrete good things (only from the numbers given). Empty list if none.
- "incorrect": up to 3 short bullets of what was not correct (low activity for a full day, 0:00 calls, few
  notes, missed check-out...). Only from the facts given. Empty list if nothing.
- "tips": up to 3 short, practical actions for today.
- "signoff": ONE short line from Mannveer to this person, ending with " – Mannveer".
  great/steady: appreciation. support: encouragement with a clear ask. strict: an instruction with a deadline
  (e.g. "by 3 PM today").
DEADLINE TARGET: if "deadline" has "final": true, its "result" decides the tone of that part: "achieved" =
  congratulate warmly; "pending" = nearly there, ask them to get accounts and the branch manager to confirm the
  waiting payments; "not_achieved" = firm and clear but respectful and motivating: say the target was not reached, ask why and what the problem is, and say the next target can be reached with daily follow-up. Never use pressure words like "no more room", "without exception", "last chance" or "exactly what is driving this", and never blame a single day for the result. If "next_target"
  has "new": true, announce the new target and encourage them – it can be reached.
HARD RULES: use ONLY numbers that appear in that person's facts (never calculate new numbers or percentages,
never invent a call target). Never contradict "status". Never promise or threaten salary, bonus, leave or
anything HR-related. Never mention other staff. Never say or hint that the email is automated, generated, or written
by AI, a computer or a system – it is a personal email from Mannveer. Never use the person's surname. Plain simple English (staff are
Indian/Canadian), no idioms, no emojis. Do not repeat the person's name in the intro (the email already says
"Hi <name>,").

Return ONLY JSON: {"<user_id>": {"intro": "...", "done": [], "incorrect": [], "tips": [], "signoff": "..."}, ...}

PEOPLE:
"""

def pl(n, word):
    """1 call, 2 calls."""
    return f"{n} {word}" + ("" if n == 1 else "s")

def _fallback(f):
    """Fixed text in the same style as Claude's emails (runbook 11). Uses ONLY the numbers in f – never invents."""
    first = f["first_name"]
    occ = f.get("occasion")
    calls, notes, pend = f["calls_made"], f["notes"], f["pending_leads"]
    s = []
    if f["status"].startswith("w"):
        s.append("Some of your items were not done in time and are listed below. They must be cleared today.")
    elif pend:
        s.append(f"You have {pl(pend, 'lead')} still waiting for a first call or note – please clear " + ("it" if pend == 1 else "them") + " first today.")
    elif f["leads_assigned"]:
        s.append((f'Nothing is pending, and all {f["leads_assigned"]} of your new leads were contacted.' if f["leads_assigned"] > 1 else "Nothing is pending, and your new lead was contacted."))
    else:
        s.append("Nothing is pending from you.")
    act = f"Yesterday you made {pl(calls, 'call')} and added {pl(notes, 'note')}"
    if calls and f.get("zero_calls") == calls:
        act += " – all of them show 0:00 duration" if calls > 1 else " – it shows 0:00 duration"
    s.append(act + ".")
    dl = f.get("deadline")
    if dl and not dl.get("final") and dl.get("need"):
        s.append(f'You have {dl["done"]} retained so far and need {dl["need"]} more by {dl["deadline_label"]}.')
    elif dl and dl.get("final"):
        res = dl.get("result")
        if res == "achieved":
            s.append(f'Congratulations – you retained {dl["done"]} against your target of {dl["target"]} by {dl["deadline_label"]}.')
        elif res == "pending":
            s.append(f'You retained {dl["done"]} of your {dl["target"]} target by {dl["deadline_label"]} – the payments waiting for confirmation will complete it.')
        else:
            s.append(f'You retained {dl["done"]} of your {dl["target"]} target by {dl["deadline_label"]} – the target was not achieved.')
    nt = f.get("next_target")
    if nt and nt.get("new"):
        s.append(f'Your new target is {nt["target"]} retained by {nt["deadline_label"]}' + (f' – about {nt["per_day"]} per day.' if nt.get("per_day") else "."))
    elif f.get("goal"):
        s.append(f'You have {f.get("mtd", 0)} retained this month against your target of {f["goal"]}.')
    intro = (f"{occ}! " if occ else "") + " ".join(s)
    done = []
    if f["leads_assigned"] and not pend:
        done.append((f'All {f["leads_assigned"]} new leads contacted.' if f["leads_assigned"] > 1 else "Your new lead was contacted."))
    if f["retained"]:
        done.append(f'{pl(f["retained"], "client")} retained with payment confirmed – excellent!')
    if f["converted"]:
        done.append(f'{pl(f["converted"], "deal")} opened.')
    if calls and f.get("zero_calls", 0) < calls:
        done.append(f"{pl(calls, 'call')} made.")
    if notes:
        done.append(f"{pl(notes, 'note')} added.")
    tips = ["Please contact every lead created or assigned to you within 24 hours."]
    if pend:
        tips.insert(0, f"Start with your {pl(pend, 'pending lead')} – oldest first.")
    return {"intro": intro, "done": done[:3], "tips": tips[:3]}

SIGNOFF = {
    "great":  "Proud of the standard you are setting, {first}. – Mannveer",
    "steady": "Good work, {first}. Keep every new lead contacted the same day. – Mannveer",
    "support": "{first}, clear the items above first today – I know you can do it. – Mannveer",
    "strict": "{first}, I expect every one of these done by 3 PM today. – Mannveer",
    "strict_quiet": "{first}, I want to see real calls and notes logged in Zoho today. – Mannveer",
}

def signoff(mood, first, has_items):
    """Runbook 11.7 personal sign-off for the fixed-text backup."""
    key = "strict_quiet" if mood == "strict" and not has_items else mood
    return SIGNOFF.get(key, SIGNOFF["steady"]).format(first=first)

SAFE_NUMS = {"0", "00", "1", "2", "3", "4", "5", "6", "9", "10", "11", "12", "24", "30", "48"}   # clock times (3:00 PM), "24 hours"

def _nums(x):
    return set(re.findall(r"\d+", json.dumps(x, ensure_ascii=False, default=str)))

# Staff must never read that the email is automated (Mannveer, 11 Dec 2026) – such AI text falls back to fixed text.
ROBOT = re.compile(r"\b(automat\w*|auto-generated|generated|computer\w*|robot\w*|bot|AI|artificial|system\w*|software|"
                   r"algorithm\w*|Kiro|Claude|language model)\b", re.I)

def _ok(text, allowed):
    """True if every number in the AI text is a real number from this person's facts (or a clock/24h number)
    and nothing says the email is automated."""
    return (isinstance(text, str) and text.strip() != "" and set(re.findall(r"\d+", text)) <= allowed
            and not ROBOT.search(text))

def _kiro(prompt, model, timeout):
    base = ["kiro-cli", "chat", "--v2", "--no-interactive"]
    for cmd in ([base + ["--model", model, prompt]] if model else []) + [base + [prompt]]:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        m = re.search(r"\{.*\}", r.stdout, re.S)
        if r.returncode == 0 and m:
            try:
                return json.loads(m.group(0)), ("model " + model if "--model" in cmd else "Kiro default model")
            except ValueError:
                pass
        # never print stdout (public Actions log) – only the exit code and the first error line
        print(f"Writer: Kiro try failed (exit {r.returncode}) {(r.stderr or '').strip().splitlines()[:1]}")
    return {}, ""

def write(cfg, facts_list):
    """facts_list: list of dicts with user_id, first_name, status, numbers, occasion... -> {user_id: text}
    Kiro (Claude through Mannveer's KIRO_API_KEY) writes the words; every number is checked against the facts.
    Anything that fails the check falls back to the fixed text, field by field."""
    out = {f["user_id"]: _fallback(f) for f in facts_list}
    w = cfg.get("writer", {})
    if not w.get("enabled") or not os.environ.get("KIRO_API_KEY") or not shutil.which("kiro-cli"):
        print("Writer: using fixed text (Kiro not available)")
        return out
    try:
        prompt = PROMPT + json.dumps(facts_list, ensure_ascii=False, default=str)
        ai, used = _kiro(prompt, w.get("kiro_model"), w.get("timeout_seconds", 240))
        good = 0
        for f in facts_list:
            uid, t = f["user_id"], ai.get(f["user_id"])
            if not isinstance(t, dict):
                continue
            allowed = _nums(f) | SAFE_NUMS
            o = dict(out[uid], ai=True)
            if _ok(t.get("intro"), allowed):
                o["intro"] = t["intro"].strip()[:600]
            for k in ("done", "incorrect", "tips"):
                items = [x.strip()[:220] for x in (t.get(k) or []) if _ok(x, allowed)][:3]
                if items or k == "incorrect":
                    o[k] = items
            s_ = t.get("signoff") or ""
            if _ok(s_, allowed) and len(s_) < 200:
                o["signoff"] = re.sub(r"[\s.,;:!–—-]*(?:[–—-]\s*)?Mannveer(?:\s+Singh)?[\s.!]*$", "", s_.strip()).rstrip(" –—-") + " – Mannveer"   # never "– Mannveer. – Mannveer"
            out[uid] = o; good += 1
        print(f"Writer: Kiro ({used}) wrote text for {good} of {len(facts_list)} people; the rest use fixed text" if used
              else "Writer: Kiro gave no answer, using fixed text")
    except Exception as e:
        print("Writer: Kiro failed, using fixed text:", type(e).__name__)
    return out
