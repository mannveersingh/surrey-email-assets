"""Personal writing with Claude through Kiro CLI (headless mode, KIRO_API_KEY).
The AI ONLY writes words. It never decides numbers or warnings. If Kiro fails, fixed text is used."""
import json, os, re, shutil, subprocess

PROMPT = """You write short, warm, professional notes for the daily CRM email of each counselor at
Surrey Immigration Consultancy (offices in Ludhiana, Karnal and Surrey BC). Sign-off is done elsewhere.

For EACH person in the JSON below, write:
- "intro": 2-3 sentences. Personal and human. Use the facts: occasion/holiday greeting if any, welcome back
  after absence, praise for good numbers or a clean streak, calm and supportive if they have a warning.
  Never invent numbers. Never contradict the status. Never threaten.
- "done": up to 3 short bullet strings praising concrete things they did (use only the given numbers).
- "tips": up to 3 short, specific, practical solutions for today (which leads to call first, what to clear,
  e.g. "Call the 3 Ai Sensy leads from yesterday before 12 PM"). Always include contacting new leads within 24 hours if they have pending leads.
Plain English, simple words (staff are Indian/Canadian; no idioms), no emojis except at most one per intro.

Return ONLY JSON: {"<user_id>": {"intro": "...", "done": ["..."], "tips": ["..."]}, ...}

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
        s.append(f'You retained {dl["done"]} of your {dl["target"]} target by {dl["deadline_label"]}.')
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

def write(cfg, facts_list):
    """facts_list: list of dicts with user_id, first_name, status, numbers, occasion... -> {user_id: text}"""
    out = {f["user_id"]: _fallback(f) for f in facts_list}
    w = cfg.get("writer", {})
    if not w.get("enabled") or not os.environ.get("KIRO_API_KEY") or not shutil.which("kiro-cli"):
        print("Writer: using fixed text (Kiro not available)")
        return out
    try:
        subprocess.run(["kiro-cli", "settings", "chat.defaultModel", w.get("kiro_model", "claude-sonnet-4.6")],
                       capture_output=True, timeout=60)
        prompt = PROMPT + json.dumps(facts_list, ensure_ascii=False, default=str)
        r = subprocess.run(["kiro-cli", "chat", "--no-interactive", prompt], capture_output=True, text=True,
                           timeout=w.get("timeout_seconds", 180))
        m = re.search(r"\{.*\}", r.stdout, re.S)
        ai = json.loads(m.group(0)) if m else {}
        for uid, t in ai.items():
            if uid in out and isinstance(t, dict) and t.get("intro"):
                out[uid] = {"ai": True, "intro": str(t["intro"])[:600], "done": [str(x)[:200] for x in t.get("done", [])][:3],
                            "tips": [str(x)[:200] for x in t.get("tips", [])][:3]}
        print(f"Writer: Kiro wrote text for {len(ai)} people")
    except Exception as e:
        print("Writer: Kiro failed, using fixed text:", e)
    return out
