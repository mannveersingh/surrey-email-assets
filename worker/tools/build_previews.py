"""Build a sample of EVERY email template (made-up data) into templates/previews/*.html.
   python worker/tools/build_previews.py            (from the repo root)
Nothing is sent. Names and numbers below are invented."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "worker", "src"))
import email_engine as EE, email_engine_extra as EX

OUT = os.path.join(ROOT, "templates", "previews")
os.makedirs(OUT, exist_ok=True)
DATE = "Friday, 04 Dec 2026"
CRM = [600, 615, 640, 660, 700, 720, 760, 790, 830, 860, 900, 930, 960, 1000, 1030]

def kp(**k):
    base = dict(leads_assigned=8, calls_made=24, calls_scheduled=5, notes=21, overdue=1, leads_created=3,
                tasks_created=2, converted=1, retained=0, crm_actions=64)
    base.update(k); return base

TREND = [{"day": d, "date": dt, "leads": l, "calls": c, "retained": r} for d, dt, l, c, r in
         [("Sat", "28 Nov", 9, 18, 1), ("Mon", "30 Nov", 12, 26, 0), ("Tue", "01 Dec", 7, 31, 2),
          ("Wed", "02 Dec", 10, 22, 0), ("Thu", "03 Dec", 6, 29, 1), ("Fri", "04 Dec", 8, 24, 0)]]
PEND = [{"name": f"Sample Lead {i}", "source": "AiSensy", "arrived": f"0{3 + i % 2} Dec 11:{10 + i} AM", "id": str(1000 + i)} for i in range(1, 7)]
TIME = {"tz": "IST", "apps": [{"name": "CRM", "minutes": CRM, "detail": "12 lead updates, 21 notes, 24 calls"},
                              {"name": "Sign", "minutes": [705, 905], "detail": "Agreements sent for signing"}]}

staff = {
 # 1. reminder + missing check-out + no retainment justification + chart + goal
 "staff_reminder_justification": dict(
    user_id="1", full_name="Aman Preet", first_name="Aman", date_label=DATE, send_date="2026-12-05",
    kpis=kp(), status="rem", warning_level=0,
    status_text="First serious miss – this is a reminder only.<br>• Sample Lead 1 – arrived 02 Dec 11:20 AM, still no call/note",
    attendance={"status": "Present", "first_in": "9:52 AM", "last_out": "", "late_by": "22 min", "shift_start": "9:30 AM"},
    deadline_target={"target": 17, "done": 6, "deadline_label": "10 December 2026", "days_left": 4, "need": 11, "per_day": 3, "final": False},
    justify={"leads_assigned": 8, "leads_created": 3, "calls": 24, "mtd": 4, "goal": 45, "closest": ["Sample Client A", "Sample Client B"]},
    trend=TREND, progress={"my_mtd": 4, "target": 300, "branch": "Ludhiana", "my_goal": 45, "need": 41, "days_left": 22, "per_day": 2},
    time=TIME, done=["You completed 24 calls.", "You added 21 notes."],
    tips=["Start with your 6 pending leads – oldest first.", "Please contact every lead created or assigned to you within 24 hours."],
    pending=PEND, pending_cap=15, overdue_items=[{"subject": "Follow up – visa file", "due": "2026-12-02", "days": 2, "id": "77", "module": "Tasks"}],
    call_first=[{"name": "Sample Lead 1", "why": "Warning risk – 2 days old", "id": "1001"}, {"name": "Sample Lead 2", "why": "New today", "id": "1002"}],
    best_time="11 AM – 1 PM (most of your calls connect then)",
    signoff="Clear the first two leads before 12 PM today. – Mannveer"),
 # 2. all clear, great day, birthday
 "staff_all_clear_birthday": dict(
    user_id="2", full_name="Neha Sharma", first_name="Neha", date_label=DATE, send_date="2026-12-05", birthday="1999-12-05",
    kpis=kp(calls_made=38, notes=35, retained=3, converted=3, overdue=0), status="ok", warning_level=0, above_team_avg=True,
    attendance={"status": "Present", "first_in": "9:24 AM", "last_out": "6:08 PM", "worked": "08:44"},
    deadline_target={"target": 17, "done": 18, "deadline_label": "10 December 2026", "days_left": 4, "need": 0, "per_day": 0, "final": False},
    trend=TREND, progress={"my_mtd": 21, "target": 300, "branch": "Ludhiana", "my_goal": 20, "need": 0, "days_left": 22, "per_day": 0, "clean_streak": 6},
    time=TIME, done=["38 calls – the most on the team.", "Every new lead contacted the same day.", "3 clients retained."],
    tips=["Keep the same pace today."], signoff="Proud of the standard you are setting, Neha. – Mannveer"),
 # 3. warning 1, strict
 "staff_warning_strict": dict(
    user_id="3", full_name="Rohit Kumar", first_name="Rohit", date_label=DATE, send_date="2026-12-05",
    kpis=kp(calls_made=2, notes=1, calls_scheduled=0, overdue=4), status="warn", warning_level=1,
    status_text="Serious miss after being told – WARNING 1.<br>• Sample Lead 3 – arrived 02 Dec, still no call/note<br>• Sample Lead 4 – arrived 02 Dec, still no call/note",
    attendance={"status": "Present", "first_in": "", "last_out": "6:01 PM"},
    deadline_target={"target": 7, "done": 1, "deadline_label": "10 December 2026", "days_left": 4, "need": 6, "per_day": 2, "final": False},
    justify={"leads_assigned": 8, "leads_created": 0, "calls": 2, "mtd": 1, "goal": 25},
    trend=TREND, progress={"my_mtd": 1, "target": 300, "branch": "Ludhiana", "my_goal": 25, "need": 24, "days_left": 22, "per_day": 2},
    time=TIME, tips=["Call Sample Lead 3 and 4 before 12 PM.", "Please contact every lead created or assigned to you within 24 hours."],
    pending=PEND[:3], pending_cap=15, signoff="I expect every one of these done by 3 PM today. – Mannveer"),
}
for name, d in staff.items():
    open(os.path.join(OUT, name + ".html"), "w").write(EE.staff_email(d))

rem = {"user_id": "1", "full_name": "Aman Preet", "first_name": "Aman", "email": "x", "office": "india", "tz": "IST",
       "time_label": "3:00 PM IST", "date_label": "Saturday, 05 Dec 2026", "grace": False, "grace_until": "",
       "counts": {"pending_leads": 3, "overdue_calls": 1, "overdue_tasks": 1, "due_today": 0, "meetings": 0, "missed_calls": 0}, "risk_count": 2,
       "leads": [{"name": f"Sample Lead {i}", "detail": "arrived 04 Dec 11:20 AM", "module": "Leads", "id": str(i), "risk": i < 3} for i in range(1, 4)],
       "overdue_calls": [{"name": "Sample Client C", "detail": "scheduled 03 Dec", "module": "Calls", "id": "9", "risk": True}],
       "overdue_tasks": [{"name": "Upload documents", "detail": "due 02 Dec", "module": "Tasks", "id": "8", "risk": False}],
       "due_today": [], "missed_calls": [], "meetings": [], "backlog_count": 0, "backlog": []}
open(os.path.join(OUT, "reminder_3pm.html"), "w").write(EX.reminder_email(rem))

row = lambda n, st, ret, mtd: {"name": n, "role": "Counselor", "leads_in": 8, "contacted": 7, "calls": 24, "notes": 20, "pending": 1,
                               "overdue": 1, "converted": 1, "retained": ret, "mtd_retained": mtd, "status": st}
branch = {"manager_first": "Ratika", "branch": "Ludhiana", "tz_label": "IST", "date_label": DATE, "month_label": "December 2026",
          "target": 300, "mtd_retained": 38, "day_retained": 6, "days_left": 22, "needed_per_day": 12, "on_pace": False,
          "team": {"leads_in": 64, "contacted": 58, "calls": 210, "missed_calls": 3, "followups_done": 40, "followups_pending": 22, "overdue": 9, "converted": 8, "meetings": 0},
          "rows": [row("Neha Sharma", "top", 3, 12), row("Aman Preet", "rem", 0, 4), row("Rohit Kumar", "w1", 0, 1), row("Simran Kaur", "ok", 2, 9)],
          "retained_list": [{"name": "Sample Client D", "detail": "Neha Sharma", "module": "Deals", "id": "5"}],
          "top": ["<b>Neha Sharma</b> – 3 retained, 38 calls"], "completed": ["40 follow-up tasks completed"],
          "not_completed": ["6 leads not contacted within 24 hours"],
          "uncontacted": [{"name": "Sample Lead 3", "detail": "Rohit · 02 Dec", "module": "Leads", "id": "3", "risk": True}],
          "overdue_list": [{"name": "Upload documents", "detail": "Aman · due 02 Dec", "module": "Tasks", "id": "8", "risk": True}],
          "at_risk_deals": [], "absent": ["Sample Absent – Absent in Zoho People"],
          "attendance_rows": [{"name": "Aman Preet", "in": "9:52 AM", "out": "", "status": "Missing check-out", "note": "Reason asked in staff email"},
                              {"name": "Rohit Kumar", "in": "", "out": "6:01 PM", "status": "Missing check-in", "note": "Reason asked in staff email"}],
          "deadline_rows": [{"name": "Rohit Kumar", "target": 7, "done": 1, "deadline_label": "10 December 2026", "days_left": 4, "per_day": 2},
                            {"name": "Aman Preet", "target": 17, "done": 6, "deadline_label": "10 December 2026", "days_left": 4, "per_day": 3},
                            {"name": "Neha Sharma", "target": 17, "done": 18, "deadline_label": "10 December 2026", "days_left": 4, "per_day": 0}],
          "zero_retained": [{"name": "Aman Preet", "leads_assigned": 8, "leads_created": 3, "calls": 24, "mtd": 4},
                            {"name": "Rohit Kumar", "leads_assigned": 8, "leads_created": 0, "calls": 2, "mtd": 1}],
          "actions": ["Retain 12 per day to reach 300 this month.", "Rohit: clear Sample Lead 3 and 4 before 12 PM."], "support": ["Rohit Kumar"]}
open(os.path.join(OUT, "branch_manager.html"), "w").write(EX.branch_email(branch))

brow = lambda n, st: {"name": n, "role": "Counselor", "leads_in": 8, "calls": 24, "overdue": 1, "converted": 1, "crm_time": "10:05–5:58", "status": st}
boss = {"date_label": DATE, "month_label": "December 2026",
        "kpis": {"leads_assigned": 92, "calls": 280, "converted": 11, "retained": 9, "warnings": 1},
        "decisions": ["Ludhiana is behind pace (38/300) – needs 12 retained per day.", "Rohit Kumar is at Warning 1."],
        "targets": [{"flag": "🇮🇳", "name": "Ludhiana", "target": 300, "mtd": 38, "day": 6, "days_left": 22, "needed_per_day": 12, "on_pace": False},
                    {"flag": "🇮🇳", "name": "Karnal", "target": 50, "mtd": 4, "day": 0, "days_left": 22, "needed_per_day": 3, "on_pace": False},
                    {"flag": "🇨🇦", "name": "Surrey Canada", "target": 200, "mtd": 21, "day": 3, "days_left": 21, "needed_per_day": 9, "on_pace": True}],
        "offices": [{"flag": "🇮🇳", "name": "Ludhiana", "verdict": "HIGH PRIORITY", "rows": [("Retained this month", "38 / 300"), ("Needed per day", 12)]},
                    {"flag": "🇮🇳", "name": "Karnal", "verdict": "WATCH", "rows": [("Retained this month", "4 / 50"), ("Needed per day", 3)]},
                    {"flag": "🇨🇦", "name": "Surrey Canada", "verdict": "STABLE", "rows": [("Retained this month", "21 / 200"), ("Needed per day", 9)]}],
        "focus_text": "<b>Ludhiana</b> needs the most focus this month.",
        "india": [brow("Neha Sharma", "top"), brow("Aman Preet", "rem"), brow("Rohit Kumar", "w1")],
        "canada": [brow("Sample Canada", "ok")], "insights": ["280 calls and 9 clients retained today."], "repeat": []}
open(os.path.join(OUT, "boss_report.html"), "w").write(EE.boss_email(boss))

prev = {"date_label": DATE, "send_label": "~9:44 AM IST",
        "warn": [{"name": "Rohit Kumar", "branch": "Ludhiana", "from": "REMINDER", "to": "WARNING 1",
                  "items": [{"name": "Sample Lead 3", "detail": "arrived 02 Dec, still no call/note", "module": "Leads", "id": "3"}]}],
        "rem": [{"name": "Aman Preet", "branch": "Ludhiana", "note": "First serious miss – reminder only.",
                 "items": [{"name": "Sample Lead 1", "detail": "arrived 02 Dec 11:20 AM", "module": "Leads", "id": "1"}]}],
        "other": ["Neha Sharma – all clear", "Simran Kaur – all clear", "Sample Absent – absent"]}
open(os.path.join(OUT, "warning_preview.html"), "w").write(EX.preview_email(prev))
print("written:", sorted(os.listdir(OUT)))
