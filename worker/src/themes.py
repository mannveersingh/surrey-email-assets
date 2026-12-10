"""Weekly email look (Mannveer, 11 Dec 2026: "change the template style and graphics so it does not look the same
every day – update every week automatically, without human work").

HOW IT WORKS (no person needed):
  * Every Monday (ISO week) the next tested THEME below is used: header colours, header layout, banner graphic,
    the band under the banner and the footer. The order is fixed, so every run in the same week looks the same.
  * Inside the week a small DAILY touch changes too: the colour strip and the "<Day> edition" label.
  * Kiro (Claude, KIRO_API_KEY) writes ONE short motto per week. It is checked (no digits, no names, no HR words,
    plain text, short) and stored in the private Supabase table worker_state as `email_theme.json`.
    If Kiro fails, a fixed motto is used. The AI never touches HTML, numbers, warnings or who gets an email.
  * Semantic colours never change: red = problem/warning, green = done, amber = waiting.
Turn it off with `email_theme: {enabled: false}` in worker/config/settings.yaml (then the classic red look is used).
"""
import json, os, re, shutil
from datetime import datetime, timezone

# Base Surrey colours used by email_engine.py – every theme replaces exactly these in the finished HTML.
BASE_GRAD = ("background-color:#8A0F17;background-image:linear-gradient(120deg,#7A0C14 0%,#8A0F17 35%,"
             "#B3121F 70%,#C8102E 100%);")
BASE = {"deep": "#8A0F17", "page": "#F4EEEE", "card": "#E7D2D3", "line": "#EBD3D5", "soft": "#FBF6F6",
        "pink": "#FDF1F1", "tint": "#FFD6D8", "tint2": "#FFE3E4"}


def _grad(a, b, c, d):
    return f"background-color:{b};background-image:linear-gradient(120deg,{a} 0%,{b} 35%,{c} 70%,{d} 100%);"


# Six tested looks. All keep Surrey red as the accent (headings, buttons and problems stay red).
THEMES = [
    dict(key="crimson", name="Surrey Crimson", header="classic", band="strip",
         grad=BASE_GRAD, deep="#8A0F17", page="#F4EEEE", card="#E7D2D3", line="#EBD3D5", soft="#FBF6F6",
         pink="#FDF1F1", tint="#FFD6D8", tint2="#FFE3E4", band_bg="#FFF6F6",
         strip=["#7A0C14", "#8A0F17", "#B3121F", "#C8102E", "#E0525F", "#F2A3AA"]),
    dict(key="navy", name="Midnight Navy", header="centered", band="chips",
         grad=_grad("#0B1A33", "#14284B", "#1F3A68", "#2B4C86"), deep="#14284B", page="#EEF1F6", card="#D3DBE8",
         line="#D8DFEA", soft="#F5F7FB", pink="#EEF2F9", tint="#C9D6F0", tint2="#DCE4F5", band_bg="#F3F6FB",
         strip=["#0B1A33", "#14284B", "#2B4C86", "#C8102E", "#6F8CC0", "#B8C7E3"]),
    dict(key="graphite", name="Graphite", header="badge", band="strip",
         grad=_grad("#1C1F26", "#2E3440", "#3B4252", "#4C566A"), deep="#2E3440", page="#F0F1F3", card="#D9DCE1",
         line="#DFE2E6", soft="#F7F8F9", pink="#F1F2F4", tint="#D8DEE9", tint2="#E5E9F0", band_bg="#F6F7F8",
         strip=["#1C1F26", "#2E3440", "#4C566A", "#C8102E", "#8892A6", "#C9CED8"]),
    dict(key="plum", name="Royal Plum", header="classic", band="chips",
         grad=_grad("#2E0F2A", "#4A1942", "#5B2150", "#7A2C68"), deep="#4A1942", page="#F4EFF3", card="#E3D3DF",
         line="#E6D8E3", soft="#FAF6F9", pink="#F7EEF5", tint="#EBCFE4", tint2="#F3E1EE", band_bg="#FAF4F8",
         strip=["#2E0F2A", "#4A1942", "#7A2C68", "#C8102E", "#B57AA6", "#E3C6DB"]),
    dict(key="teal", name="Deep Teal", header="centered", band="strip",
         grad=_grad("#06303A", "#0F4C5C", "#13687A", "#1B7F94"), deep="#0F4C5C", page="#EDF4F5", card="#CFE1E4",
         line="#D4E5E8", soft="#F4F9FA", pink="#EAF4F6", tint="#BFE3EA", tint2="#D7EEF2", band_bg="#F2F8F9",
         strip=["#06303A", "#0F4C5C", "#1B7F94", "#C8102E", "#6FB3C2", "#BFE0E7"]),
    dict(key="wine", name="Wine & Gold", header="badge", band="chips",
         grad=_grad("#3D0A14", "#5C1220", "#6E1526", "#8E1B30"), deep="#5C1220", page="#F6F0EE", card="#E8D6D2",
         line="#EBDCD8", soft="#FBF7F6", pink="#F8EFED", tint="#F3D9B1", tint2="#F7E6CB", band_bg="#FFF9F0",
         strip=["#3D0A14", "#5C1220", "#8E1B30", "#C8102E", "#C9A04A", "#EAD39C"]),
]

FIXED_MOTTOS = [
    "Every lead deserves a call today, not tomorrow.",
    "Fast first calls build trust that turns into retained clients.",
    "A clear note today saves a lost client tomorrow.",
    "Follow up with care, confirm with proof, close with confidence.",
    "Small daily habits build the biggest results.",
    "Retained clients are the true measure of our work.",
    "Listen first, guide clearly, and always follow up.",
    "Consistency beats intensity – show up for every lead, every day.",
    "Your next call could change a family's future.",
    "Quality notes and quick follow-ups win every week.",
]

ICONS = [("Retainment Target", "🏆"), ("3 PM Reminder", "⏰"), ("Branch Manager", "🏢"), ("Sales Team", "📈"),
         ("Warning Preview", "🛡️"), ("Your Week", "🗓️"), ("Daily CRM", "📊")]

_BANNED = re.compile(r"\d|\b(salary|bonus|fire|fired|firing|terminat\w*|warning\w*|punish\w*|leave|money|pay|cut|lazy|fail\w*)\b", re.I)

# The theme for this run (set by run.py through setup(); None = classic look, e.g. local previews).
CURRENT = None


def week_key(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def pick(d, cfg=None, motto=None, focus=None):
    """The theme for date d (a date). Same theme for the whole ISO week; daily touch from the weekday."""
    tcfg = (cfg or {}).get("email_theme") or {}
    y, w, wd = d.isocalendar()
    themes = THEMES
    if tcfg.get("fixed"):
        themes = [t for t in THEMES if t["key"] == tcfg["fixed"]] or THEMES
    t = dict(themes[(y * 53 + w) % len(themes)])
    k = (wd - 1) % len(t["strip"])
    t.update(week=week_key(d), weekday=d.strftime("%A"), strip=t["strip"][k:] + t["strip"][:k],
             motto=motto or FIXED_MOTTOS[(y * 53 + w) % len(FIXED_MOTTOS)], focus=focus or "")
    return t


def _clean(s, lo, hi):
    """Plain short text only (no digits, names checked by the prompt, no HR words, no markup)."""
    if not isinstance(s, str):
        return None
    s = " ".join(s.split()).strip().strip('"').strip()
    if not (lo <= len(s) <= hi) or _BANNED.search(s) or re.search(r"[<>{}\[\]@#*_/\\|]", s):
        return None
    if not re.fullmatch(r"[A-Za-z ,.'’!:;\-–]+", s):
        return None
    return s


MOTTO_PROMPT = """You write ONE fresh weekly motto for the daily CRM emails of Surrey Immigration Consultancy
(immigration counselors in Ludhiana, Karnal and Surrey BC). The company's main goal is RETAINMENT: clients who
pay and are confirmed. Daily habits that matter: call every new lead within 24 hours, write a clear note after
every call, follow up on time, ask the accounts team to confirm payments.
Return ONLY JSON: {"motto": "...", "focus": "..."}
- motto: one positive, professional sentence, 6 to 14 words, simple English for Indian and Canadian staff.
- focus: 2 to 4 words naming this week's habit (for example "Same-day first calls").
RULES: no numbers or digits, no names, no emojis, no quotes, no idioms, nothing about salary, bonus, leave,
warnings or punishment. Do NOT repeat or closely copy any of these recent mottos: """


def _kiro_motto(cfg, past):
    w = cfg.get("writer", {})
    if not w.get("enabled") or not os.environ.get("KIRO_API_KEY") or not shutil.which("kiro-cli"):
        return None, None
    try:
        import writer as W
        ai, used = W._kiro(MOTTO_PROMPT + json.dumps(past[-8:], ensure_ascii=False), w.get("kiro_model"), 120)
        m, f = _clean(ai.get("motto"), 25, 110), _clean(ai.get("focus"), 4, 34)
        if m and m not in past:
            print(f"Theme: Kiro ({used}) wrote this week's motto")
            return m, f
        print("Theme: Kiro motto did not pass the checks – fixed motto used")
    except Exception as e:
        print("Theme: Kiro motto failed:", type(e).__name__)
    return None, None


def setup(cfg, d, save=True):
    """Pick this week's theme and motto. Writes the motto once per week to worker_state (email_theme.json).
    Never raises: on any problem the fixed motto is used. Returns the theme (also kept in CURRENT)."""
    global CURRENT
    if not ((cfg.get("email_theme") or {}).get("enabled", True)):
        CURRENT = None
        return None
    wk = week_key(d)
    st, motto, focus = {}, None, None
    try:
        import state as S
        st = S.load("email_theme.json", {}) or {}
        if st.get("week") == wk:
            motto, focus = st.get("motto"), st.get("focus")
        else:
            past = st.get("past", [])
            motto, focus = _kiro_motto(cfg, past)
            src = "kiro" if motto else "fixed"
            t = pick(d, cfg, motto, focus)
            motto, focus = t["motto"], t["focus"]
            new = {"week": wk, "theme": t["key"], "theme_name": t["name"], "motto": motto, "focus": focus,
                   "source": src, "written": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "past": (past + [motto])[-12:]}
            if save:
                S.save("email_theme.json", new)
                print(f"Theme: week {wk} -> {t['name']} (motto: {src}) saved")
    except Exception as e:
        print("Theme: state not available, fixed motto used:", type(e).__name__)
    CURRENT = pick(d, cfg, motto, focus)
    print(f"Theme: {CURRENT['name']} · {CURRENT['weekday']} edition · week {CURRENT['week']}")
    return CURRENT


def recolor(html_text, t):
    """Swap the base Surrey colours for the theme colours in a finished email (all templates, one place)."""
    if not t or t["key"] == "crimson":
        return html_text
    out = html_text.replace(BASE_GRAD, t["grad"])
    for k, v in BASE.items():
        out = out.replace(v, t[k])
    return out


def icon_for(title):
    for k, ic in ICONS:
        if k.lower() in title.lower():
            return ic
    return "📊"
