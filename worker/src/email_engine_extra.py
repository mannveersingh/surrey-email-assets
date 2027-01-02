"""Surrey Immigration – extra email templates (added 22 Nov 2026, branch reports generalised 25 Nov 2026).
Needs email_engine.py (project doc claude/surrey-email-engine.py) saved in the same folder.
Usage:
  python3 email_engine_extra.py reminder data.json out_dir/   -> 3 PM pending-activities email per staff (out_dir/<user_id>.html)
  python3 email_engine_extra.py branch   data.json out.html   -> Branch Manager daily report (Ludhiana / Karnal / Surrey Canada)
  python3 email_engine_extra.py ratika   data.json out.html   -> same as branch (kept for the Ludhiana scheduled task)
Schemas: see runbook sections 8 and 9."""
import json, sys, os
from email_engine import (E, CRM_BASE, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT,
                          shell, kpis, h, section, badge, alert, numbered, link_table)

def url(module, rid):
    return f"{CRM_BASE}{module}/{rid}"

def risk_table(head, rows, more=0, compact=False):
    """rows: [dict(name, detail, module, id, risk(bool))] – adds a WARNING RISK badge."""
    r = ""
    for i, x in enumerate(rows):
        bg = "#FFF4F4" if x.get("risk") else (SOFT if i % 2 else "#fff")
        tag = ((f' <b style="color:{RED};font-size:10px;">⚠ RISK</b>' if compact else " " + badge("WARNING RISK", "w")) if x.get("risk") else "")
        r += (f'<tr style="background:{bg};"><td style="padding:9px 10px;border-bottom:1px solid {LINE};font-weight:600;">{E(x["name"])}{tag}'
              f'<div style="font-size:11px;font-weight:400;color:{GREY};margin-top:2px;">{E(x["detail"])}</div></td>'
              f'<td align="right" style="padding:9px 10px;border-bottom:1px solid {LINE};white-space:nowrap;"><a href="{E(url(x["module"], x["id"]))}" style="color:{RED};font-weight:700;text-decoration:none;">Open →</a></td></tr>')
    if more:
        r += f'<tr><td colspan="2" style="padding:10px;color:{GREY};font-size:12px;">+ {more} more in Zoho CRM</td></tr>'
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">'
            f'<tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">{E(head[0])} · {E(head[1])}</td><td style="padding:9px 10px;"></td></tr>{r}</table>')

def block(title, rows, head, cap, empty):
    if not rows:
        return section(h(title, GREEN) + f'<p style="margin:0;font-size:13px;color:{GREEN};">✔ {empty}</p>')
    rows = sorted(rows, key=lambda x: not x.get("risk"))
    return section(h(f"{title} ({len(rows)})", RED) + risk_table(head, rows[:cap], max(0, len(rows) - cap)))

# ---------------------------------------------------------------- 3 PM REMINDER
def reminder_email(d):
    """d: user_id, full_name, first_name, email, office, tz, time_label, date_label, grace (bool), grace_until,
    counts{pending_leads, overdue_calls, overdue_tasks, due_today, meetings, missed_calls}, risk_count,
    leads[], overdue_calls[], overdue_tasks[], due_today[], missed_calls[], meetings[], backlog_count, backlog[]
    each item = {name, detail, module, id, risk}"""
    c = d["counts"]
    col = lambda v: RED if v else GREEN
    live = d.get("followups_ok", True)          # False = these numbers could not be read from Zoho: leave them out
    body = kpis([(c["pending_leads"], "Leads to follow up", col(c["pending_leads"])),
                 (c["overdue_calls"], "Overdue calls", col(c["overdue_calls"])),
                 (c["overdue_tasks"], "Overdue tasks", col(c["overdue_tasks"]))]
                + ([(c["missed_calls"], "Missed calls to return", col(c["missed_calls"])),
                    (c["due_today"], "Due today, not done", AMBER if c["due_today"] else GREEN)] if live else []))
    rc = d.get("risk_count", 0)
    if d.get("grace"):
        box = alert(f'{badge("TRAINING PERIOD", "info")} &nbsp;<b>You are in your 5-day training period (until {E(d["grace_until"])}).</b><br>'
                    'No warnings will be issued during this time, but please use this list to practise completing every activity before you leave today.')
    elif rc:
        box = alert(f'{badge("ACTION BEFORE END OF DAY", "w")} &nbsp;<b>{rc} item(s) marked WARNING RISK</b> will count as a serious miss in tomorrow\'s report if they are not done today.<br>'
                    'A serious miss is a lead with no call, note or scheduled call after 24 hours, or a task or call more than 2 days overdue.')
    elif sum(c.values()):
        box = alert(f'{badge("REMINDER", "rem")} &nbsp;<b>No warning risk right now.</b> Please still finish the items below before the end of the day.')
    else:
        box = alert(f'{badge("ALL CLEAR", "ok")} &nbsp;<b>Great work. Nothing is pending in CRM right now.</b>', "green")
    body += section(f'<p style="margin:0 0 14px;">Hi <b>{E(d["first_name"])}</b>,</p>'
                    f'<p style="margin:0 0 16px;">This is your <b>{E(d["time_label"])}</b> check of Zoho CRM. Below is everything still pending for you right now, '
                    f'so you can complete it before your shift ends. Click <b>Open →</b> to go straight to the record.</p>{box}')
    body += block("🔥 Leads waiting for a call, note or scheduled call", d["leads"], ("Lead", "Source · Arrived"), 25, "Every new lead has been contacted.")
    body += block("📞 Overdue scheduled calls", d["overdue_calls"], ("Call", "Was due"), 15, "No overdue calls.")
    body += block("⏰ Overdue tasks", d["overdue_tasks"], ("Task", "Was due"), 15, "No overdue tasks.")
    if live: body += block("📲 Missed calls not returned", d["missed_calls"], ("Caller", "Missed at"), 15, "Every missed call has been returned.")
    if live: body += block("🗓 Calls, tasks and follow-ups due today", d["due_today"], ("Item", "Due"), 15, "Nothing else due today.")
    if live: body += block("🤝 Meetings today / pending", d["meetings"], ("Meeting", "Time"), 10, "No meetings booked in CRM today.")
    if d.get("backlog_count"):
        body += section(h(f"📦 Older backlog: {d['backlog_count']} lead(s) from before 20 Nov with no call or note", DEEP)
                        + f'<p style="margin:0 0 10px;font-size:13px;color:#374151;">These do not cause warnings, but please clear them when you have time.</p>'
                        + risk_table(("Lead", "Source · Arrived"), d["backlog"][:10], max(0, d["backlog_count"] - 10)))
    body += section(h("✅ Before you leave today") + numbered([
        "Clear every item marked <b>WARNING RISK</b> first.",
        "Call each lead and <b>log the call</b>. If there is no answer, <b>schedule a follow-up call</b>.",
        "Add a <b>note</b> with the outcome on every lead you worked on.",
        "Mark tasks <b>Completed</b> or move them to a new date. Do not leave them overdue."]))
    body += section(f'<table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td class="btn" style="{GRAD}border-radius:8px;"><a href="{CRM_BASE}Leads" style="display:inline-block;padding:13px 28px;color:#fff;font-weight:700;font-size:14px;text-decoration:none;{FONT}">Open Zoho CRM</a></td></tr></table>', "18px 28px")
    body += section(f'<p style="margin:0;font-size:13px;color:#374151;">If something here is wrong, reply to this email and it will be corrected.</p><p style="margin:16px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br><span style="color:{GREY};">CRM Administration · Surrey Immigration Consultancy</span></p>', "6px 28px 4px")
    return shell("Pending Activities – 3 PM Reminder", f'{E(d["full_name"])} · {E(d["date_label"])}', body)

# ---------------------------------------------------------------- BRANCH MANAGER (Ludhiana / Karnal / Surrey Canada)
def branch_email(d):
    """d: manager_first (default "Ratika"), branch (default "Ludhiana"), tz_label ("IST"/"PT"),
    date_label, month_label, target, mtd_retained, day_retained, days_left, needed_per_day, on_pace (bool),
    team{leads_in, contacted, calls, missed_calls, followups_done, followups_pending, overdue, converted, meetings},
    rows[{name, role, leads_in, contacted, calls, notes, pending, overdue, converted, retained, mtd_retained, status}],
    retained_list[{name, detail, module, id}], top[html], completed[html],
    not_completed[html], uncontacted[{name, detail, module, id, risk}], overdue_list[...], at_risk_deals[...],
    absent[html], actions[html], support[html], former[{name, mtd}] (deactivated staff whose retained still count)"""
    mgr = d.get("manager_first", "Ratika"); br = d.get("branch", "Ludhiana")
    t = d["team"]
    pct = round(100 * d["mtd_retained"] / d["target"]) if d["target"] else 0
    tcol = GREEN if d["on_pace"] else (AMBER if pct >= 50 else RED)
    body = kpis([(f'{d["mtd_retained"]}/{d["target"]}', "Retained this month vs target", tcol),
                 (d["day_retained"], "Retained on report day", GREEN if d["day_retained"] else GREY),
                 (d["needed_per_day"], "Needed per working day", AMBER),
                 (t["calls"], "Calls completed", DEEP),
                 (t["overdue"], "Overdue items", RED if t["overdue"] else GREEN)])
    bar = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:6px 0 4px;"><tr>'
           f'<td style="background:#EFE3E4;border-radius:6px;height:14px;font-size:0;line-height:0;"><div style="width:{max(2, min(pct, 100))}%;background:{tcol};height:14px;border-radius:6px;"></div></td></tr></table>'
           f'<div style="font-size:12px;color:{GREY};">{pct}% of the {E(d["month_label"])} target of <b>{d["target"]}</b> · '
           f'{max(0, d["target"] - d["mtd_retained"])} still needed · {d["days_left"]} working day(s) left · need <b>{d["needed_per_day"]}</b> retained per day</div>')
    if d.get("former"):                       # deactivated staff: their retained clients still count for the branch
        who = ", ".join(f'{E(x["name"])} {x["mtd"]}' for x in d["former"])
        bar += (f'<div style="font-size:12px;color:{GREY};margin-top:4px;">Includes <b>{sum(x["mtd"] for x in d["former"])}</b> '
                f'retained this month by former team members: {who}.</div>')
    verdict = ("The team is <b>on pace</b> for the monthly target." if d["on_pace"] else
               "The team is <b>behind pace</b> for the monthly target. Focus on the action plan below.")
    body += section(f'<p style="margin:0 0 12px;">Dear <b>{E(mgr)}</b>,</p><p style="margin:0 0 14px;">Here is the {E(br)} team\'s Zoho CRM report for <b>{E(d["date_label"])}</b> ({E(d.get("tz_label", "IST"))}). {verdict}</p>{bar}')
    # the target result comes first (Mannveer, 21 Dec 2026)
    if d.get("deadline_final"):
        body += deadline_final_section(d["deadline_final"], mgr)
        if d.get("terminations"):
            import result_engine as RE          # lazy: only on a result day (runbook 12.9)
            body += "".join(RE.branch_termination(t, mgr) for t in d["terminations"])
    # A
    body += section(h("A. Team performance") + numbered([
        f'Leads received: <b>{t["leads_in"]}</b> · contacted (call, note or scheduled call): <b>{t["contacted"]}</b>',
        f'Calls completed: <b>{t["calls"]}</b>' + (f' · missed calls not yet returned: <b>{t["missed_calls"]}</b>' if t["missed_calls"] is not None else ""),
        (f'Follow-up tasks completed: <b>{t["followups_done"]}</b> · open and not yet due: <b>{t["followups_pending"]}</b> · ' if t["followups_done"] is not None else "")
        + f'overdue tasks and calls: <b>{t["overdue"]}</b>',
        f'Converted to deals: <b>{t["converted"]}</b>' + (f' · meetings in CRM: <b>{t["meetings"]}</b>' if t["meetings"] is not None else "")]))
    # employee table – Contacted, Conv., Ret. hide on phones (class hm)
    heads = [("Leads", "hm"), ("Contacted", "hm"), ("Calls", ""), ("Pend.", ""), ("Over&shy;due", ""), ("Conv.", "hm"), ("Ret.", "hm"), ("MTD", "")]
    th = "".join(f'<td align="center" {f"class={c} " if c else ""}style="padding:8px 2px;font-weight:700;font-size:11px;">{x}</td>' for x, c in heads)
    SC = {"ok": (GREEN, "On track"), "rem": (AMBER, "Reminder"), "new": (GREY, "New"), "absent": (GREY, "Absent"), "top": (GREEN, "Top"),
          "w1": (RED, "Warning 1"), "w2": (RED, "Warning 2"), "w3": (RED, "Warning 3"), "w4": (RED, "Final"), "review": (DEEP, "Review")}
    tr = ""
    for i, r in enumerate(d["rows"]):
        c, lab = SC.get(r["status"], (GREY, r["status"]))
        vals = [r["leads_in"], r["contacted"], r["calls"], r["pending"], r["overdue"], r["converted"], r["retained"], r["mtd_retained"]]
        cells = "".join(f'<td align="center" {f"class={heads[j][1]} " if heads[j][1] else ""}style="padding:7px 2px;border-bottom:1px solid {LINE};">{E(v)}</td>' for j, v in enumerate(vals))
        bg = "#FDF2F2" if r["status"] in ("w1", "w2", "w3", "w4", "review") else (SOFT if i % 2 else "#fff")
        tr += (f'<tr style="background:{bg};"><td style="padding:7px;border-bottom:1px solid {LINE};font-weight:600;">{E(r["name"])}'
               f'<div style="font-size:10px;font-weight:400;color:{GREY};">{E(r.get("role", ""))}</div></td>{cells}'
               f'<td style="padding:7px 4px;border-bottom:1px solid {LINE};color:{c};font-weight:700;font-size:11px;">{lab}</td></tr>')
    body += section(h("Employee-wise performance") + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl tbw" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;"><tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Team member</td>{th}<td style="padding:8px 4px;font-weight:700;">Status</td></tr>{tr}</table>'
                    + f'<p style="margin:6px 0 0;font-size:11px;color:{GREY};">Pend. = leads from 20 Nov onward with no call or note by anyone. Overdue = open tasks and scheduled calls past their due date. Ret. = Initial Payment Confirmation "Yes" with Date Confirmation on that day, credited to the deal’s Counselor Owner. MTD = retained this month.</p>')
    # B
    b = list(d.get("completed", []))
    if d.get("top"): b += d["top"]
    body += section(h("B. Activities completed", GREEN) + (numbered(b) if b else '<p style="margin:0;font-size:13px;">No completed activities recorded.</p>'))
    if d.get("retained_list"):
        body += section(h(f"💰 Deals retained on the report day ({len(d['retained_list'])})", GREEN) + risk_table(("Deal", "Counselor"), d["retained_list"][:8], max(0, len(d["retained_list"]) - 8), compact=True))
    # C
    body += section(h("C. Activities not completed", RED) + (numbered(d["not_completed"]) if d.get("not_completed") else '<p style="margin:0;font-size:13px;">Everything was completed.</p>'))
    if d.get("uncontacted"):
        body += section(h(f"Leads not contacted ({len(d['uncontacted'])})", RED) + risk_table(("Lead", "Counselor · Arrived"), sorted(d["uncontacted"], key=lambda x: not x.get("risk"))[:8], max(0, len(d["uncontacted"]) - 8), compact=True))
    if d.get("overdue_list"):
        ol = sorted(d["overdue_list"], key=lambda x: not x.get("risk"))
        body += section(h(f"Overdue calls and tasks ({len(ol)})", RED) + risk_table(("Item", "Counselor · Due"), ol[:8], max(0, len(ol) - 8), compact=True))
    if d.get("at_risk_deals"):
        body += section(h(f"Deals needing immediate attention ({len(d['at_risk_deals'])})", AMBER) + risk_table(("Deal", "Counselor · Reason"), d["at_risk_deals"][:8], max(0, len(d["at_risk_deals"]) - 8), compact=True))
    if d.get("absent"):
        body += section(h("Attendance") + numbered(d["absent"]))
    if d.get("attendance_rows"):
        ar = ""
        for i, r in enumerate(d["attendance_rows"]):
            bad_in, bad_out = not r.get("in"), not r.get("out")
            flag = r.get("flag") or ("Absent" if r.get("status") == "Absent" else ("No check-in" if bad_in and bad_out is False else ""))
            ar += (f'<tr style="background:{"#FDF2F2" if (bad_in or bad_out) and r.get("status")!="Absent" else (SOFT if i%2 else "#fff")};"><td style="padding:7px;border-bottom:1px solid {LINE};font-weight:600;">{E(r["name"])}</td>'
                   f'<td align="center" style="padding:7px;border-bottom:1px solid {LINE};color:{RED if bad_in else "#2B2B2B"};font-weight:{700 if bad_in else 400};">{E(r.get("in") or ("–" if r.get("status")=="Absent" else "Missing"))}</td>'
                   f'<td align="center" style="padding:7px;border-bottom:1px solid {LINE};color:{RED if bad_out else "#2B2B2B"};font-weight:{700 if bad_out else 400};">{E(r.get("out") or ("–" if r.get("status")=="Absent" else "Missing"))}</td>'
                   f'<td style="padding:7px;border-bottom:1px solid {LINE};font-size:11px;color:{GREY};">{E(r.get("note",""))}</td></tr>')
        body += section(h("🕘 Attendance – check-in and check-out") + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;"><tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Team member</td><td align="center" style="padding:8px;font-weight:700;">Check-in</td><td align="center" style="padding:8px;font-weight:700;">Check-out</td><td style="padding:8px;font-weight:700;">Note</td></tr>{ar}</table>'
                        + f'<p style="margin:6px 0 0;font-size:11.5px;color:{GREY};">Red = missing in Zoho People. Each person with a missing check-in or check-out has been asked for the reason in their own email (unless it was an approved half day). Please make sure they regularize it today.</p>')
    if d.get("payment_requests"):
        body += payment_requests_section(d["payment_requests"], mgr)
    if d.get("deadline_rows"):
        D_ = d["deadline_rows"]; lab = D_[0]["deadline_label"]; final = D_[0].get("final")
        rows = ""
        for i, x in enumerate(D_):
            need = max(0, x["target"] - x["done"]); ok = need == 0
            st = (f'<b style="color:{GREEN};">Achieved</b>' if ok else
                  (f'<b style="color:{RED};">NOT achieved</b>' if final else f'<b style="color:{RED};">{x.get("per_day", need)}/day needed</b>'))
            rows += (f'<tr style="background:{SOFT if i % 2 else "#fff"};"><td style="padding:8px;border-bottom:1px solid {LINE};font-weight:600;">{E(x["name"])}</td>'
                     f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{x["target"]}</td>'
                     f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};font-weight:800;color:{GREEN if ok else DEEP};">{x["done"]}</td>'
                     f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{need}</td>'
                     f'<td style="padding:8px;border-bottom:1px solid {LINE};font-size:11px;">{st}</td></tr>')
        tt = sum(x["target"] for x in D_); td = sum(x["done"] for x in D_)
        dl = D_[0].get("days_left", 0)
        head = (f"Final result for {E(lab)}." if final else
                f"🚀 <b>New target</b> from {E(D_[0].get('start_label', ''))}, set in the dashboard. Every team member has been told their number in today's email. "
                f"<b>{dl}</b> working day{'s' if dl != 1 else ''} to go. Staff who do not reach their target by {E(lab)} will face management action or a warning."
                if D_[0].get("new") else
                f"<b>{dl}</b> working day{'s' if dl != 1 else ''} left. Staff who do not reach their target by {E(lab)} will face management action or a warning.")
        body += section(h(f"{'🚀 New retainment target' if D_[0].get('new') else '🎯 Retainment targets'} – by {E(lab)}", RED) +
                        f'<p style="margin:0 0 10px;font-size:13px;">{head} Team: <b>{td}</b> / <b>{tt}</b> retained.</p>'
                        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;">'
                        f'<tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Team member</td><td align="center" style="padding:8px;font-weight:700;">Target</td>'
                        f'<td align="center" style="padding:8px;font-weight:700;">Retained</td><td align="center" style="padding:8px;font-weight:700;">Still needed</td>'
                        f'<td style="padding:8px;font-weight:700;">Status</td></tr>{rows}</table>')
    if d.get("zero_retained"):
        zr = d["zero_retained"]
        rows = ""
        for i, x in enumerate(zr):
            x = x if isinstance(x, dict) else {"name": x}
            rows += (f'<tr style="background:{SOFT if i % 2 else "#fff"};"><td style="padding:8px;border-bottom:1px solid {LINE};font-weight:600;">{E(x["name"])}</td>'
                     + "".join(f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{E(x.get(k, "–"))}</td>' for k in ("leads_assigned", "leads_created", "calls"))
                     + f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};color:{RED};font-weight:800;">0</td>'
                     + f'<td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{E(x.get("mtd", "–"))}</td></tr>')
        tbl = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl tbs" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;background:#fff;margin:10px 0;">'
               f'<tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Counselor</td><td align="center" style="padding:8px;font-weight:700;">Leads assigned</td>'
               f'<td align="center" style="padding:8px;font-weight:700;">Leads created</td><td align="center" style="padding:8px;font-weight:700;">Calls</td>'
               f'<td align="center" style="padding:8px;font-weight:700;">Retained</td><td align="center" style="padding:8px;font-weight:700;">Month</td></tr>{rows}</table>')
        body += section(alert(f'<b style="color:{RED};font-size:14px;">💬 Retainment check – justification needed ({len(zr)})</b><br>'
                              f'These counselors were present and had leads to work on, but retained <b>no client</b> on the report day:'
                              + tbl +
                              f'Each of them has been asked in their own email to reply with a justification. '
                              f'<b>Please reply to this email with the branch justification</b>: why no payment was confirmed, '
                              f'which clients will be retained this week, and what you will do today to close them.'))
    # D
    body += section(alert('<b style="color:' + RED + ';font-size:14px;">D. Your action plan for today</b><br>' + "<br>".join(f"<b>{i}.</b> {x}" for i, x in enumerate(d["actions"], 1))))
    if d.get("support"):
        body += section(h("Team members who need support or supervision") + numbered(d["support"]))
    body += section(f'<table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td class="btn" style="{GRAD}border-radius:8px;"><a href="{CRM_BASE}Deals" style="display:inline-block;padding:13px 28px;color:#fff;font-weight:700;font-size:14px;text-decoration:none;{FONT}">Open Zoho CRM</a></td></tr></table>', "18px 28px")
    body += section(f'<p style="margin:6px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br><span style="color:{GREY};">CRM Administration · Surrey Immigration Consultancy</span></p>')
    return shell(f"Branch Manager Daily Report – {br}", E(d["date_label"]), body, 680)

ratika_email = branch_email  # backwards compatible name

# ---------------------------------------------------------------- DEADLINE RESULT for branch manager / boss (runbook 12.8)
def _tile(icon, n, label, col, bg):
    return (f'<td align="center" class="stt" style="padding:12px 4px;background:{bg};border:1px solid {LINE};border-top:4px solid {col};border-radius:10px;{FONT}">'
            f'<div style="font-size:22px;line-height:1;">{icon}</div><div class="sn" style="font-size:24px;font-weight:800;color:{col};margin-top:4px;">{n}</div>'
            f'<div class="sl" style="font-size:11px;color:{GREY};margin-top:2px;line-height:1.3;">{label}</div></td>')

def deadline_scoreboard(df):
    """3 tiles + team bar. df: {label, team_target, team_done, rows[{cat}]}"""
    rows = df["rows"]
    n = lambda c: sum(1 for r in rows if r["cat"] == c)
    pct = round(100 * df["team_done"] / df["team_target"]) if df["team_target"] else 0
    col = GREEN if pct >= 100 else (AMBER if pct >= 75 else RED)
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="6" style="table-layout:fixed;"><tr>'
            + _tile("🏆", n("achieved"), "Achieved", GREEN, "#F1FAF4") + _tile("⏳", n("pending"), "Payment confirmation pending", AMBER, "#FFF8EC")
            + _tile("⚠️", n("missed"), "Not achieved", RED, "#FDF2F2") + '</tr></table>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:8px 0 2px;"><tr><td style="background:#EFE3E4;border-radius:7px;height:12px;font-size:0;line-height:0;">'
            f'<div style="width:{max(2, min(pct, 100))}%;background:{col};height:12px;border-radius:7px;"></div></td></tr></table>'
            f'<div style="font-size:12.5px;color:#374151;">Team: <b>{df["team_done"]}</b> of <b>{df["team_target"]}</b> retained ({pct}%) · {E(df.get("period", ""))}</div>')

def _result_badge(r):
    return {"achieved": badge("🏆 ACHIEVED", "ok"), "pending": badge("⏳ CONFIRM PAYMENT", "rem")}.get(r["cat"], badge("NOT ACHIEVED", "w"))

def deadline_final_section(df, manager="Ratika"):
    """Branch manager: who achieved, whose payment confirmation is pending, who missed (call them in) + focus guide."""
    rows = df["rows"]
    tr = ""
    for i, r in enumerate(rows):
        bg = "#F1FAF4" if r["cat"] == "achieved" else ("#FFF8EC" if r["cat"] == "pending" else "#FDF2F2")
        tr += (f'<tr style="background:{bg};"><td style="padding:8px;border-bottom:1px solid {LINE};font-weight:600;">{E(r["name"])}'
               + (f'<div style="font-size:10px;color:{RED};font-weight:700;">{E(r["warning"])}{"" if "approval" in r["warning"] or "SENT" in r["warning"] or "TERMINATED" in r["warning"] else " issued"}</div>' if r.get("warning") else "")
               + (f'<div style="font-size:10px;color:{GREEN};font-weight:700;">ALL WARNINGS REMOVED</div>' if r.get("cleared") else "") + '</td>'
               f'<td align="center" style="padding:8px 2px;border-bottom:1px solid {LINE};">{r["target"]}</td>'
               f'<td align="center" style="padding:8px 2px;border-bottom:1px solid {LINE};font-weight:800;color:{GREEN if r["cat"] == "achieved" else DEEP};">{r["done"]}</td>'
               f'<td align="center" style="padding:8px 2px;border-bottom:1px solid {LINE};color:{AMBER};font-weight:700;">{r["requests"] or "–"}</td>'
               f'<td style="padding:8px 4px;border-bottom:1px solid {LINE};">{_result_badge(r)}</td></tr>')
    table = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl tbw" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;margin-top:10px;">'
             f'<tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Team member</td><td align="center" style="padding:8px 2px;font-weight:700;">Target</td>'
             f'<td align="center" style="padding:8px 2px;font-weight:700;">Retained</td><td align="center" style="padding:8px 2px;font-weight:700;">Waiting confirm.</td>'
             f'<td style="padding:8px 4px;font-weight:700;">Result</td></tr>{tr}</table>')
    out = section(h(f"🏁 {E(df['label'])} retainment target – final result", DEEP) + deadline_scoreboard(df) + table)
    ach = [r for r in rows if r["cat"] == "achieved"]
    if ach:
        out += section(alert('<b style="color:' + GREEN + ';font-size:14px;">🏆 Achieved – please congratulate them in front of the team today</b><br>'
                             + "<br>".join(f'🥇 <b>{E(r["name"])}</b> – {r["done"]} of {r["target"]}' + (f' ({r["done"] - r["target"]} above target)' if r["done"] > r["target"] else "") for r in ach)
                             + '<br><span style="color:#374151;">Ask them to share in the morning meeting how they follow up clients until payment – the rest of the team can copy it.</span>', "green"))
    pend = [r for r in rows if r["cat"] == "pending"]
    if pend:
        out += section(alert(f'<b style="color:{AMBER};font-size:14px;">⏳ Payment confirmation pending – nearly there</b><br>'
                             + "<br>".join(f'<b>{E(r["name"])}</b> – {r["done"]} of {r["target"]}, {r["requests"]} payment(s) waiting for accounts' for r in pend)
                             + '<br>They complete the target as soon as accounts confirm these payments – see the 💳 list below.', "green"))
    miss = [r for r in rows if r["cat"] == "missed" and "TERMINATION" not in (r.get("warning") or "")]
    if miss:
        cards = ""
        for r in miss:
            facts = [f'{r["done"]} of {r["target"]} – <b style="color:{RED};">{r["short"]} short</b>',
                     f'{r["leads"]} leads got · {r["calls"]} calls ({r["calls_per_day"]}/day)',
                     f'0 retained on {r["zero_days"]} of {r["work_days"]} days']
            if r.get("conv") is not None:
                facts.append(f'{r["conv"]}% of leads retained' + (f' (achievers: {r["team_conv"]}%)' if r.get("team_conv") is not None else ""))
            if r.get("month"):
                m = r["month"]
                facts.append(f'{E(m["month"])} leads: {m["received"]} received, {m["cold"]} cold, {m["clients"]} clients, <b>{m["pending"]} pending</b>')
            cards += (f'<tr><td style="padding:9px 10px;border-bottom:1px solid {LINE};{FONT}"><b style="color:{DEEP};">{E(r["name"])}</b>'
                      + (f' &nbsp;{badge(r["warning"], "w")}' if r.get("warning") else "")
                      + f'<div style="font-size:12px;color:#374151;margin-top:3px;line-height:1.6;">' + " · ".join(facts) + '</div>'
                      + (f'<div style="font-size:12px;color:{AMBER};margin-top:2px;"><b>Ask about:</b> {r["ask"]}</div>' if r.get("ask") else "")
                      + '</td></tr>')
        out += section(h(f"⚠️ Not achieved ({len(miss)}) – call each of them into your office today", RED)
                       + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-left:5px solid {RED};border-radius:8px;background:#FFF9F9;">{cards}</table>'
                       + f'<div style="font-size:13px;font-weight:800;color:{DEEP};margin:12px 0 6px;">How to run each meeting</div>'
                       + numbered(["<b>Call them in one by one today.</b> Each has been asked in their own email for a written justification and to meet you.",
                                   "<b>Ask why the target was missed and listen first.</b> Go through their clients one by one: lead quality, client objections, documents, price, decision delays, follow-up gaps.",
                                   "<b>Agree a solution for every problem</b> – e.g. you join the call for a hard client, documents are chased the same day, a senior counselor helps.",
                                   "<b>Write down a daily plan for the new target</b> with them: their number per day and the named clients they will close this week.",
                                   "<b>Reply to this email by end of day</b> with each person's reason and the agreed plan."]))
    if df.get("guide"):
        out += section(alert(f'<b style="color:{DEEP};font-size:14px;">🧭 {E(manager)}, how to reach the next target – where to focus</b><br>'
                             + "<br>".join(f"<b>{i}.</b> {x}" for i, x in enumerate(df["guide"], 1))))
    return out

def payment_requests_section(rq, manager="Ratika"):
    """Branch manager, every day: deals with Initial Payment Request ticked but Initial Payment Confirmation not 'Yes'.
    rq: [{name, id, who, status, reason}]"""
    if not rq: return ""
    tr = ""
    for i, x in enumerate(rq[:15]):
        st = E(x.get("status") or "Not checked yet") + (f'<br><span style="color:{RED};">{E(x["reason"])}</span>' if x.get("reason") else "")
        tr += (f'<tr style="background:{SOFT if i % 2 else "#fff"};"><td style="padding:8px;border-bottom:1px solid {LINE};font-weight:600;">{E(x["name"])}</td>'
               f'<td style="padding:8px 4px;border-bottom:1px solid {LINE};">{E(x.get("who") or "")}</td>'
               f'<td style="padding:8px 4px;border-bottom:1px solid {LINE};font-size:11px;color:{AMBER};font-weight:700;">{st}</td>'
               f'<td align="right" style="padding:8px;border-bottom:1px solid {LINE};white-space:nowrap;"><a href="{E(url("Deals", x["id"]))}" style="color:{RED};font-weight:700;text-decoration:none;">Open →</a></td></tr>')
    more = f'<tr><td colspan="4" style="padding:8px;color:{GREY};font-size:12px;">+ {len(rq) - 15} more in Zoho CRM</td></tr>' if len(rq) > 15 else ""
    tbl = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl tbw" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;background:#fff;margin-top:10px;">'
           f'<tr style="{GRAD}color:#fff;"><td style="padding:8px;font-weight:700;">Client (deal)</td><td style="padding:8px 4px;font-weight:700;">Counselor</td>'
           f'<td style="padding:8px 4px;font-weight:700;">Accounts status</td><td></td></tr>{tr}{more}</table>')
    return section(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:2px solid #F3C77A;border-radius:12px;background:#FFF8EC;">'
                   f'<tr><td class="al" style="padding:14px 16px;{FONT}font-size:13px;line-height:1.7;">'
                   f'<div style="font-size:15px;font-weight:800;color:{AMBER};">💳 Initial Payment Request ticked – payment NOT confirmed ({len(rq)})</div>'
                   f'<b>{E(manager)}, please check each of these deals today and send them to the accounts department</b> so they set '
                   f'<b>Initial Payment Confirmation</b> to <b>Yes</b>. Every confirmed payment counts as a retained client for the counselor and '
                   f'for the branch target. Where accounts marked "Payment Not Received" or "Not Clear", get the payment proof and reference number '
                   f'from the counselor and send it to accounts.{tbl}</td></tr></table>')

def boss_deadline_section(blocks):
    """Boss report on the day after a deadline. blocks: [{branch, flag, label, period, team_target, team_done, rows[...], requests[...]}]"""
    out = ""
    for b in blocks:
        rows = b["rows"]
        names = lambda c: ", ".join(f'{E(r["name"])} ({r["done"]}/{r["target"]}' + (f', {E(r["warning"])}' if r.get("warning") else "") + ')' for r in rows if r["cat"] == c)
        lines = []
        if names("achieved"): lines.append(f'🏆 <b>Achieved:</b> {names("achieved")}')
        if names("pending"): lines.append(f'⏳ <b>Complete once accounts confirm the payment:</b> {names("pending")}')
        if names("missed"): lines.append(f'⚠️ <b>Not achieved – warning, justification asked, branch manager to meet them today:</b> {names("missed")}')
        if b.get("requests"): lines.append(f'💳 <b>{len(b["requests"])}</b> payment request(s) are waiting for accounts confirmation.')
        out += section(h(f'🏁 {b["flag"]} {E(b["branch"])} – {E(b["label"])} retainment target result', DEEP) + deadline_scoreboard(b)
                       + f'<p style="margin:10px 0 0;font-size:13px;line-height:1.8;">' + "<br>".join(lines) + '</p>')
    return out

def manager_review_section(items):
    """Boss report: branches not on target – the problem and the solution. items: [{flag, branch, manager, problems[], solutions[]}]"""
    if not items: return ""
    out = ""
    for it in items:
        out += (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-top:4px solid {RED};border-radius:10px;margin-bottom:10px;">'
                f'<tr><td style="padding:12px 14px;{FONT}font-size:13px;line-height:1.65;">'
                f'<div style="font-size:15px;font-weight:800;color:{DEEP};">{it["flag"]} {E(it["branch"])} – branch manager {E(it["manager"])}</div>'
                f'<div style="font-weight:800;color:{RED};margin-top:8px;">Problem</div>' + numbered(it["problems"])
                + f'<div style="font-weight:800;color:{GREEN};margin-top:4px;">Solution</div>' + numbered(it["solutions"]) + '</td></tr></table>')
    return section(h("🧑‍💼 Branch managers behind target – problem and solution", RED) + out)

# ---------------------------------------------------------------- 7 AM WARNING PREVIEW (Mannveer only)
def preview_email(d):
    """d: date_label, send_label ('~9:44 AM'), warn[{name, branch, from, to, items[{name, detail, module, id}]}],
    rem[{name, branch, note, items[...]}], other[str]"""
    W, R_, O = d.get("warn", []), d.get("rem", []), d.get("other", [])
    body = kpis([(len(W), "Will get a warning", RED if W else GREEN), (len(R_), "Reminder only", AMBER if R_ else GREEN),
                 (len(O), "Clean / absent / grace", GREEN)])
    body += section(f'<p style="margin:0 0 10px;">Hi <b>Mannveer</b>,</p><p style="margin:0;">This is what today\'s staff run will send at '
                    f'<b>{E(d.get("send_label", "9:30 AM"))}</b>, based on live CRM data for report day <b>{E(d["date_label"])}</b>. '
                    f'Reply before the run to change anything.</p>')
    def items(xs):
        return "".join(f'<div style="font-size:12px;margin-top:3px;">• <a href="{E(url(x["module"], x["id"]))}" style="color:{RED};font-weight:600;text-decoration:none;">{E(x["name"])}</a> <span style="color:{GREY};">– {E(x["detail"])}</span></div>' for x in xs[:8])
    if W:
        rows = "".join(f'<tr style="background:{"#FDF2F2" if i % 2 == 0 else "#fff"};"><td valign="top" style="padding:10px;border-bottom:1px solid {LINE};"><b>{E(w["name"])}</b>'
                       f'<div style="font-size:11px;color:{GREY};">{E(w.get("branch", ""))}</div></td>'
                       f'<td valign="top" style="padding:10px;border-bottom:1px solid {LINE};white-space:nowrap;">{badge(w["from"], "info")}<br>↓<br>{badge(w["to"], "w")}</td>'
                       f'<td valign="top" style="padding:10px;border-bottom:1px solid {LINE};">{items(w.get("items", []))}</td></tr>' for i, w in enumerate(W))
        body += section(h("⚠️ Will get a WARNING", RED) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;">'
                        f'<tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">Team member</td><td style="padding:9px 10px;font-weight:700;">Level</td><td style="padding:9px 10px;font-weight:700;">Uncleared 3 PM items</td></tr>{rows}</table>')
    else:
        body += section(h("⚠️ Will get a WARNING", GREEN) + f'<p style="margin:0;color:{GREEN};font-weight:700;">✔ Nobody gets a warning today.</p>')
    if R_:
        rows = "".join(f'<tr style="background:{SOFT if i % 2 else "#fff"};"><td valign="top" style="padding:10px;border-bottom:1px solid {LINE};"><b>{E(r["name"])}</b>'
                       f'<div style="font-size:11px;color:{GREY};">{E(r.get("branch", ""))}</div></td><td valign="top" style="padding:10px;border-bottom:1px solid {LINE};">'
                       f'{E(r.get("note", ""))}{items(r.get("items", []))}</td></tr>' for i, r in enumerate(R_))
        body += section(h("🔔 Reminder only", AMBER) + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;">'
                        f'<tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">Team member</td><td style="padding:9px 10px;font-weight:700;">Reason</td></tr>{rows}</table>')
    if O:
        body += section(h("✅ Clean / grace / absent", GREEN) + f'<p style="margin:0;font-size:13px;line-height:1.8;">{"<br>".join(E(x) for x in O)}</p>')
    body += section(f'<p style="margin:6px 0 22px;font-size:12px;color:{GREY};">Preview from live CRM data. Nothing has been sent to staff yet.</p>')
    return shell("Warning Preview – India", E(d["date_label"]), body, 640)

if __name__ == "__main__":
    mode, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    data = json.load(open(src))
    if mode == "reminder":
        os.makedirs(out, exist_ok=True)
        for u in data["staff"]:
            u.setdefault("date_label", data.get("date_label", "")); u.setdefault("time_label", data.get("time_label", "3:00 PM"))
            open(os.path.join(out, f'{u["user_id"]}.html'), "w").write(reminder_email(u))
        print(f'{len(data["staff"])} reminder emails written to {out}')
    elif mode in ("branch", "ratika"):
        open(out, "w").write(branch_email(data)); print("branch manager email written to", out)
