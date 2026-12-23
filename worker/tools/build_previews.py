"""Build a sample of EVERY email template (made-up data) into templates/previews/*.html.
   python worker/tools/build_previews.py            (from the repo root)
Nothing is sent. Names and numbers below are invented."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "worker", "src"))
import email_engine as EE, email_engine_extra as EX, themes as TH
from datetime import date

# Weekly look (themes.py): previews use the theme of the build week; templates/previews/themes/ shows all six.
TH.CURRENT = TH.pick(date.today(), focus="Same-day first calls")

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
# ---- deadline result day (runbook 12.8): achieved / payment pending / not achieved + the NEW target launch
DAYS = [{"d": a, "n": b} for a, b in [("Fri", "11 Dec"), ("Sat", "12 Dec"), ("Mon", "14 Dec"), ("Tue", "15 Dec"), ("Wed", "16 Dec"),
                                       ("Thu", "17 Dec"), ("Fri", "18 Dec"), ("Sat", "19 Dec")]]
NEWT = {"target": 17, "done": 0, "need": 17, "days_left": 8, "per_day": 3, "deadline_label": "20 December 2026",
        "start_label": "11 December 2026", "final": False, "new": True, "days": DAYS}
FR = lambda **k: dict({"target": 17, "done": 18, "short": 0, "cat": "achieved", "cleared": 2, "requests": [], "start_label": "1 December 2026",
                       "deadline_label": "10 December 2026", "leads": 64, "calls": 212, "work_days": 9, "zero_days": 2, "conv": 28,
                       "calls_per_day": 23.6, "team_conv": 26, "team_calls_per_day": 22.1}, **k)
REQ = [{"name": "Sample Client E", "id": "51", "status": "Not checked yet", "reason": ""},
       {"name": "Sample Client F", "id": "52", "status": "Not Clear", "reason": "Payment Not Received"}]
DL_DATE = "Thursday, 10 Dec 2026"
staff["staff_target_achieved"] = dict(staff["staff_all_clear_birthday"], date_label=DL_DATE, send_date="2026-12-11", birthday=None,
    deadline_result=FR(), manager_first="Ratika", deadline_target=NEWT,
    intro="Nothing is pending, and all 8 of your new leads were contacted. Congratulations – you retained 18 against your target of 17 by 10 December 2026. Your new target is 17 retained by 20 December 2026 – about 3 per day.")
staff["staff_target_pending"] = dict(staff["staff_reminder_justification"], date_label=DL_DATE, send_date="2026-12-11",
    deadline_result=FR(done=15, short=2, cat="pending", requests=REQ, zero_days=3, conv=23), manager_first="Ratika", deadline_target=NEWT,
    justify=None, status="ok", status_text="", pending=[], overdue_items=[], kpis=kp(overdue=0, retained=1))
staff["staff_target_missed"] = dict(staff["staff_warning_strict"], date_label=DL_DATE, send_date="2026-12-11", warning_level=2,
    status_text="Retainment target for 10 December 2026 not achieved (5 of 17) – WARNING 2.",
    deadline_result=FR(done=5, short=12, cat="missed", requests=REQ[:1], leads=58, calls=96, zero_days=6, conv=9, calls_per_day=10.7),
    manager_first="Ratika", deadline_warning="WARNING 2", deadline_target=dict(NEWT, per_day=3), justify=None,
    signoff="Rohit, reply with your justification and meet Ratika today. – Mannveer")
MON = lambda r, c, k: {"month": "December", "received": r, "cold": c, "clients": k, "pending": r - c - k}
for _k, _m in (("staff_target_achieved", MON(64, 14, 22)), ("staff_target_pending", MON(58, 15, 16)), ("staff_target_missed", MON(71, 24, 6))):
    staff[_k]["deadline_result"]["month"] = _m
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
          "former": [{"name": "Former Member A", "mtd": 12}],      # deactivated staff: still counted in the 38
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

FROW = lambda n, cat, t, dn, w=None, rq=0, **k: dict({"name": n, "cat": cat, "target": t, "done": dn, "short": max(0, t - dn), "requests": rq,
        "warning": w, "leads": 60, "calls": 190, "calls_per_day": 21.1, "conv": round(100 * dn / 60), "team_conv": 26, "zero_days": 3,
        "work_days": 9, "ask": ""}, **k)
final = {"label": "10 December 2026", "period": "1 December 2026 – 10 December 2026", "team_target": 58, "team_done": 43,
         "rows": [FROW("Rohit Kumar", "missed", 7, 5, "WARNING 2", 1, calls_per_day=10.7, zero_days=6, ask="why so few calls per day; 6 leads still without a call or note"),
                  FROW("Aman Preet", "missed", 17, 12, "WARNING 1", ask="which clients were close to paying and what stopped them"),
                  FROW("Simran Kaur", "pending", 17, 15, rq=2), FROW("Neha Sharma", "achieved", 17, 18)],
         "requests": [dict(REQ[0], who="Simran Kaur"), dict(REQ[1], who="Simran Kaur"), {"name": "Sample Client G", "id": "53", "status": "No", "reason": "", "who": "Rohit Kumar"}],
         "guide": ["<b>Team number:</b> 58 retained needed by 20 December 2026 in 8 working days = <b>8 per day</b> for the team. Start every morning with a 10-minute huddle.",
                   "<b>Payments first:</b> 3 clients already have Initial Payment Request ticked – get accounts to confirm them today.",
                   "<b>Pair people up:</b> let Neha (achieved) sit with the people who missed for one hour this week.",
                   "<b>Check retained every evening</b> against each person's daily number and help the same day."]}
final["rows"][0]["month"], final["rows"][1]["month"] = MON(71, 24, 6), MON(66, 20, 13)
newrows = [{"name": n, "target": t, "done": 0, "deadline_label": "20 December 2026", "start_label": "11 December 2026", "days_left": 8,
            "per_day": -(-t // 8), "new": True} for n, t in [("Rohit Kumar", 10), ("Aman Preet", 17), ("Simran Kaur", 17), ("Neha Sharma", 17)]]
open(os.path.join(OUT, "branch_manager_deadline_result.html"), "w").write(EX.branch_email(dict(branch, date_label=DL_DATE, deadline_final=final, deadline_rows=newrows)))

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
boss_dl = dict(boss, date_label="Friday, 11 Dec 2026", deadline_blocks=[dict(final, branch="Ludhiana", flag="🇮🇳")],
               manager_review=[{"flag": "🇮🇳", "branch": "Ludhiana", "manager": "Ratika",
                                "problems": ["Behind the monthly pace: <b>38 of 300</b> retained (13%) – needs <b>12 per working day</b> from now.",
                                             "<b>2 of 4</b> people missed the 10 December 2026 target (team 43 of 58): Rohit Kumar 5/7, Aman Preet 12/17.",
                                             "<b>7</b> leads in the branch still have no call or note."],
                                "solutions": ["Ratika holds a 10-minute target huddle every morning.",
                                              "Ratika meets Rohit, Aman one by one today and reports back to Mannveer.",
                                              "Accounts to confirm the 3 payments already requested by counselors."]}])
open(os.path.join(OUT, "boss_report_deadline_result.html"), "w").write(EE.boss_email(boss_dl))

prev = {"date_label": DATE, "send_label": "~9:44 AM IST",
        "warn": [{"name": "Rohit Kumar", "branch": "Ludhiana", "from": "REMINDER", "to": "WARNING 1",
                  "items": [{"name": "Sample Lead 3", "detail": "arrived 02 Dec, still no call/note", "module": "Leads", "id": "3"}]}],
        "rem": [{"name": "Aman Preet", "branch": "Ludhiana", "note": "First serious miss – reminder only.",
                 "items": [{"name": "Sample Lead 1", "detail": "arrived 02 Dec 11:20 AM", "module": "Leads", "id": "1"}]}],
        "other": ["Neha Sharma – all clear", "Simran Kaur – all clear", "Sample Absent – absent"]}
open(os.path.join(OUT, "warning_preview.html"), "w").write(EX.preview_email(prev))
GAL = os.path.join(OUT, "themes"); os.makedirs(GAL, exist_ok=True)
for i, t in enumerate(TH.THEMES):
    TH.CURRENT = dict(TH.pick(date(2026, 12, 14 + i)), **{k: v for k, v in t.items() if k != "strip"}, focus="Same-day first calls")
    open(os.path.join(GAL, f"{i + 1}_{t['key']}_staff.html"), "w").write(EE.staff_email(staff["staff_target_achieved"]))
    open(os.path.join(GAL, f"{i + 1}_{t['key']}_branch.html"), "w").write(EX.branch_email(branch))
print("written:", sorted(os.listdir(OUT)), "+ themes/", sorted(os.listdir(GAL)))

# ---------------------------------------------------------------- FILING department (added 14 Dec 2026) – made-up data
import filing_engine as FE, filing_head as FH
_att = {"status": "Present", "first_in": "9:41 AM", "last_out": "", "worked": "", "half_day": False}
_opp = [{"deal": "7001 Sample Client A", "id": "1", "group": "7001", "phone": "+91 90000 00001", "stage": "Second Payment Request", "amount": 45000.0, "currency": "Indian Rupee", "missing": []},
        {"deal": "7002 Sample Client B", "id": "2", "group": "–", "phone": "+91 90000 00002", "stage": "Application in process", "amount": 30000.0, "currency": "Indian Rupee", "missing": ["Group code"]}]
_miss = [{"deal": "7300 Sample New Client", "id": "3", "group": "7300", "phone": "+91 90000 00003", "stage": "Caseworker Assigned", "assigned": "11 Dec 2026, 10:34 AM", "hours": 70, "source": "history"}]
_fd = dict(user={"id": "u1", "first_name": "Sample", "full_name": "Sample Officer"}, report_day="2026-12-12", date_label="Saturday, 12 Dec 2026",
           month_label="December 2026", attendance=_att, daily_target=66000.0, collected=40000.0, met=False, shortfall=26000.0,
           collections=[{"deal": "9001 Sample Paid Client", "id": "4", "group": "9001", "stage": "Second Payment Received", "amount": 40000.0}],
           other_currency=[], monthly_target=528000.0, mtd=55000.0, month_pending=473000.0, days_left=6, per_day_needed=78834,
           period={"start": "11 Dec", "end": "20 Dec 2026", "days": 8, "label": "11–20 Dec 2026"},
           trend=[{"day": d, "date": f"{i} Dec", "amount": a} for i, (d, a) in enumerate(zip(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], [70000, 20000, 0, 90000, 15000, 40000]), 7)],
           opportunities=_opp, misses=_miss, due_soon=[], need=78834, plan=_opp, plan_total=75000.0, pipeline_due=75000.0,
           gaps=[{"deal": "7002 Sample Client B", "id": "2", "missing": ["Group code"]}],
           apps=[{"name": "CRM", "minutes": [615, 660, 720, 840, 905], "detail": "3 deal updates, 2 notes"},
                 {"name": "Forms", "minutes": [700], "detail": "1 form entry submitted: Lead Owner Change Request"},
                 {"name": "WorkDrive", "minutes": [], "status": "na", "note": "Tracked by management in WorkDrive reports"}], warned=[])
open(os.path.join(OUT, "filing_daily.html"), "w").write(FE.filing_email(dict(_fd, mode="daily")))
open(os.path.join(OUT, "filing_4pm.html"), "w").write(FE.filing_email(dict(_fd, mode="4pm", need=26000)))
_team = {f"u{i}": dict(_fd, mode="daily", user={"id": f"u{i}", "first_name": n.split()[0], "full_name": n}, collected=c, met=c >= 66000,
                       shortfall=max(0, 66000 - c), attendance=dict(_att, last_out="6:05 PM" if i % 2 else ""))
         for i, (n, c) in enumerate([("Officer One", 86800), ("Officer Two", 30000), ("Officer Three", 78000)])}
_un = [{"deal": "Sample Retained Client", "id": "5", "group": "–", "phone": "+91 90000 00005", "stage": "Signed Agreement",
        "office": "Ludhiana", "owner": "Sample Counselor", "retained": "2026-12-10", "days": 4}]
_cfg = {"filing": {"head_name": "Filing Head"}}
open(os.path.join(OUT, "filing_head_report.html"), "w").write(FH.head_email(_cfg, _team, _un, [("Officer Two", 1)]))
_rows = [{"name": n.split()[1] if " " in n else n, "full": n, "amount": a, "payments": [{"deal": "7001 Sample Client A", "id": "1", "group": "7001", "amount": a}] if a else [],
          "files": [{"deal": "7002 Sample Client B", "id": "2", "group": "7002"}] if a else []}
         for n, a in [("Officer One", 86800), ("Officer Two", 0), ("Officer Three", 78000)]]
open(os.path.join(OUT, "filing_evening_summary.html"), "w").write(FH.evening_email("Saturday, 12 Dec 2026", _rows, 164800, 2, "", "Filing Head"))
print("filing previews written")

# ---------------------------------------------------------------- MARKETING team lead report (added 17 Dec 2026) – made-up data
import marketing_engine as MKE
from datetime import datetime as _dt
from zoneinfo import ZoneInfo as _Z
_t = _dt(2026, 12, 16, 12, 2, tzinfo=_Z("Asia/Kolkata"))
_per = [{"id": f"m{i}", "name": n, "role": r, "branch": b, "created_y": i % 4, "assigned_y": 3, "cold_y": i % 3, "owned_m": 40 + i,
         "created_m": 20 + i, "ret_y": i % 2, "ret_m": i, "roi": round(100 * i / (20 + i), 1), "rank": 0}
        for i, (n, r, b) in enumerate([("Counselor One", "Counselor", "ludhiana"), ("OTC One", "OTC Department", "ludhiana"),
                                       ("Counselor Two", "Counselor", "karnal"), ("Manager One", "Manager Canada Team", "surrey_canada"),
                                       ("Sales One", "Sales Canada Team", "surrey_canada")])]
for _br in ("ludhiana", "karnal", "surrey_canada"):
    for _k, _p in enumerate(sorted([p for p in _per if p["branch"] == _br], key=lambda p: -p["roi"]), 1):
        _p["rank"] = _k
_md = {"day": "2026-12-16", "date_label": "Wednesday, 16 Dec 2026", "month_label": "December 2026", "per": _per,
       "tot": {"ludhiana": {"created": 5, "assigned": 12, "cold": 6, "ret": 2}, "karnal": {"created": 1, "assigned": 4, "cold": 2, "ret": 0},
               "surrey_canada": {"created": 2, "assigned": 3, "cold": 0, "ret": 1}},
       "cold": [{"id": "1", "lead": "Sample Cold Lead", "phone": "+91 90000 00001", "office": "Karnal", "by_id": "m2", "by": "Counselor Two", "at": _t,
                 "note": "Client not interested right now – call again next month."}],
       "untouched": [{"id": "2", "lead": "Sample New Lead", "phone": "+91 90000 00002", "owner": "Marketing", "source": "Advertisement", "office": "Ludhiana", "created": _t}],
       "cold_all": 8, "cold_team": 8, "ret_all": 3, "created_all": 8, "assigned_all": 19, "given_in": 4, "moved_out": 1,
       "watch_names": ["Reema Rawalia", "Rakesh", "Boota Sidhu", "Mannveer Singh"],
       "suggest": {"ludhiana": [{"id": "1", "name": "Test Counselor A", "role": "Counselor", "calls": 24, "noted": 22, "roi": 12.5, "ret_m": 3, "score": 80},
                                {"id": "2", "name": "Test Counselor B", "role": "OTC Department", "calls": 18, "noted": 15, "roi": 8, "ret_m": 2, "score": 66}],
                   "karnal": [], "surrey_canada": [{"id": "3", "name": "Test Sales C", "role": "Sales Canada Team", "calls": 9, "noted": 9, "roi": 0, "ret_m": 0, "score": 52}]}}
open(os.path.join(OUT, "marketing_lead_report.html"), "w").write(MKE.marketing_email(_md))
print("marketing preview written")

# ---------------------------------------------------------------- RESULT DAY (added 21 Dec 2026) – made-up data
import copy
import result_day as RD, result_engine as RE
TH.CURRENT = TH.pick(date.today(), focus="Same-day first calls")
open(os.path.join(OUT, "result_day_notice.html"), "w").write(RE.notice_email({
    "manager": "Ratika", "branch": "Ludhiana", "date_label": "Friday, 11 Dec 2026", "until": "11:30 AM", "at": "12:00 PM", "deadline_label": "10 December 2026",
    "rows": [{"name": r["name"], "target": r["target"], "done": r["done"], "waiting": r["requests"]} for r in final["rows"]], "requests": final["requests"]}))
def _act(c, n, h, ret, out=True):
    days = [{"day": a, "date": b, "in": "9:41 AM", "out": "6:04 PM" if out or i % 3 else "", "present": i != 4, "status": "Absent" if i == 4 else "Present", "leads": 6 + i % 3,
             "calls": c + i % 4, "notes": n + i % 3, "retained": 1 if i in ret else 0, "hours": h - i % 2, "first": "10:05 AM", "last": "5:20 PM"}
            for i, (a, b) in enumerate([("Tue", "01 Dec"), ("Wed", "02 Dec"), ("Thu", "03 Dec"), ("Fri", "04 Dec"), ("Sat", "05 Dec"), ("Mon", "07 Dec"), ("Tue", "08 Dec"), ("Wed", "09 Dec"), ("Thu", "10 Dec")])]
    t = lambda k: sum(x[k] for x in days if x["present"])
    return {"days": days, "present": 8, "work_days": 9, "leads": t("leads"), "calls": t("calls"), "notes": t("notes"), "retained": t("retained"), "calls_pd": round(t("calls") / 8, 1),
            "notes_pd": round(t("notes") / 8, 1), "hours_pd": round(t("hours") / 8, 1), "no_activity": 0, "missing": 0 if out else 2, "forms": c // 4}
_fr = dict(staff["staff_target_missed"]["deadline_result"], start_label="1 December 2026", zero_days=6, done=2, short=15)
_rv = RD.review({"a": _act(9, 7, 4, (2, 7), False), "b": _act(22, 19, 7, (0, 1, 2)), "c": _act(26, 21, 8, (3, 5, 6))}, "a", _fr, MON(71, 24, 6), 6, 4)
_tm = {"name": "Sample Counselor", "sent": True, "result": _fr, "month": MON(71, 24, 6), "review": _rv}
open(os.path.join(OUT, "termination_notice.html"), "w").write(RE.termination_email({"full_name": "Sample Counselor", "first_name": "Sample", "manager": "Ratika",
    "date_label": "Friday, 11 Dec 2026", "result": _fr, "month": _tm["month"], "review": _rv}))
_b = copy.deepcopy(dict(branch, date_label=DL_DATE, deadline_final=final, deadline_rows=newrows))
_b["deadline_final"]["rows"].insert(0, dict(FROW("Sample Counselor", "missed", 17, 2, "TERMINATION NOTICE SENT"), month=_tm["month"])); _b["terminations"] = [_tm]
open(os.path.join(OUT, "branch_manager_result_day.html"), "w").write(EX.branch_email(_b))
print("result-day previews written")
