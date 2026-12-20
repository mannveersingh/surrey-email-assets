"""Templates for the result day (runbook 12.9): Result Day Notice (branch manager, 9:30 AM), termination letter, and the
termination card in the branch report. Numbers come from result_day.py / run.py; nothing is calculated here."""
from email_engine import (E, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT, shell, h, section, badge, alert,
                          numbered, ladder, graphic, _stats, _deal_rows)

SIGN = (f'<p style="margin:14px 0 22px;font-size:13px;">Kind regards,<br><b>Mannveer Singh</b><br><span style="color:{GREY};">CRM Administration · '
        f'Surrey Immigration Consultancy</span></p>')
TH_ = lambda t, a="center": f'<td align="{a}" style="padding:8px 4px;font-weight:700;">{t}</td>'
TD_ = lambda t, a="center", x="": f'<td align="{a}" style="padding:8px 4px;border-bottom:1px solid {LINE};{x}">{t}</td>'


def _table(head, rows, cls="tbl tbw"):
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="{cls}" style="font-size:12px;border:1px solid {LINE};'
            f'border-collapse:separate;border-radius:8px;overflow:hidden;"><tr style="{GRAD}color:#fff;">{head}</tr>{rows}</table>')


def notice_email(d):
    """9:30 AM on the result day (Mannveer, 21 Dec 2026: professional; pending work until payments_until, result at send_at).
    d: {manager, branch, date_label, until, at, deadline_label, rows[{name, target, done, waiting}], requests[]}"""
    rows = sorted(d["rows"], key=lambda r: r["done"] / max(1, r["target"]))
    tr = ""
    for i, r in enumerate(rows):
        need = max(0, r["target"] - r["done"])
        st = (f'<b style="color:{GREEN};">Completed</b>' if not need else
              f'<b style="color:{AMBER};">Payment confirmation</b>' if r["waiting"] >= need else f'<b style="color:{RED};">{need} more needed</b>')
        tr += (f'<tr style="background:{SOFT if i % 2 else "#fff"};">' + TD_(E(r["name"]), "left", "padding-left:8px;font-weight:600;") + TD_(r["target"])
               + TD_(f'<b>{r["done"]}</b>') + TD_(r["waiting"] or "–", x=f"color:{AMBER};font-weight:700;") + TD_(st, "left") + '</tr>')
    tt, td = sum(r["target"] for r in rows), sum(r["done"] for r in rows)
    until, at = E(d["until"]), E(d["at"])
    body = section(
        f'<p style="margin:0 0 12px;">Dear <b>{E(d["manager"])}</b>,</p>'
        + graphic("result-day-noon", f'Pending work until {d["until"]} – results at {d["at"]}')
        + f'<p style="margin:0 0 12px;">Today is the result day for the retainment target ending on <b>{E(d["deadline_label"])}</b>. '
          f'The results will be announced at <b>{at}</b>.</p>'
        + f'<p style="margin:0 0 14px;">Please inform all staff members that <b>any pending work must be completed before {until}</b>: '
          f'client payments, payment confirmations and CRM updates. Work completed after {until} may not be included in the result.</p>'
        + alert(f'<b style="color:{DEEP};font-size:14px;">Message for your team</b><br>“Please complete all pending payments, payment confirmations '
                f'and CRM updates before <b>{until}</b>. The target results will be announced at <b>{at}</b>. If you have any problem, please email me.”'))
    body += section(h("Current status of each team member") + f'<p style="margin:0 0 10px;font-size:13px;">Team total: <b>{td}</b> of <b>{tt}</b> retained.</p>'
                    + _table(TH_("Team member", "left") + TH_("Target") + TH_("Retained") + TH_("Awaiting confirmation") + TH_("Status", "left"), tr))
    body += section(h(f"Actions before {until}") + numbered([
        "<b>Speak with each team member who is still short of the target</b> and agree which clients can complete their payment this morning.",
        "<b>Ask the accounts department to confirm every waiting payment.</b> A payment counts only when Initial Payment Confirmation is Yes and the Date Confirmation is filled.",
        "<b>Make sure the CRM is up to date:</b> Counselor Owner, payment request, call notes and lead status."]))
    if d.get("requests"):
        body += section(h(f"Payments awaiting confirmation ({len(d['requests'])})", AMBER)
                        + _deal_rows([dict(x, name=f'{x["name"]} – {x["who"]}' if x.get("who") else x["name"]) for x in d["requests"]]))
    body += section(f'<p style="margin:0;font-size:13px;">At {at}, each team member will receive their result, and you will receive the full branch report '
                    f'with the result of every team member.</p>' + SIGN)
    return shell(f"Result Day Notice – {d['branch']}", E(d["date_label"]), body, 680)


def termination_email(d):
    """Official letter (Mannveer, 21 Dec 2026). d: {full_name, first_name, manager, branch, date_label, result{...}, month{...},
    review{me, team, mistakes[], verdict}}. Facts only; the report of the period is the annexure."""
    r, m, v = d["result"], d.get("month"), d["review"]
    me, team = v["me"], v["team"]
    mgr, name = E(d["manager"]), E(d["full_name"])
    P = lambda t, x="": f'<p style="margin:0 0 12px;text-align:justify;{x}">{t}</p>'
    letter = (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;margin:0 0 16px;"><tr>'
        f'<td valign="top" style="color:{GREY};">Date: <b style="color:#222;">{E(d["date_label"])}</b></td>'
        f'<td valign="top" align="right" style="color:{GREY};">Ref: Performance warning policy – Warning 4</td></tr></table>'
        + P(f'To<br><b>{name}</b><br>Surrey Immigration Consultancy{", " + E(d["branch"]) if d.get("branch") else ""}', "text-align:left;")
        + P(f'<b>Subject: Notice of Termination of Employment</b>', f"text-align:left;border-bottom:1px solid {LINE};padding-bottom:10px;")
        + P(f'Dear {name},', "text-align:left;")
        + P(f'This letter is to formally inform you that the management of Surrey Immigration Consultancy has decided to '
            f'<b>terminate your employment</b>. {mgr}, Branch Manager, will confirm your last working day and the handover of your work in '
            f'a meeting with you today.')
        + P(f'This decision has been taken under the company\'s performance warning policy. You had already reached Warning 3. '
            f'Your retainment target for the period <b>{E(r["start_label"])} to {E(r["deadline_label"])}</b> was <b>{r["target"]}</b> retained clients, '
            f'and you completed <b>{r["done"]}</b> ({r["short"]} short). As communicated before the deadline, a missed target adds one warning level. '
            f'This result brings you to <b>Warning 4</b>, the final level of the policy, which leads to the termination of employment.')
        + P('The main reasons for this decision are listed below. A full report of your work in this period is attached at the end of this letter '
            '(Annexure).'))
    body = section(letter + numbered(v["mistakes"]))
    body += section(h("Next steps") + P("You are required to:", "text-align:left;") + numbered([
        f'<b>Meet {mgr} (Branch Manager) immediately today.</b>',
        f'<b>Hand over all your work to {mgr}:</b> pending leads, open deals, client documents and follow-up dates.',
        "<b>Update the final notes in the CRM today</b>, so that no client is left without an answer."])
        + P("If you believe that any figure in this letter is incorrect, please reply to this email today with the details and inform "
            f"{mgr} in your meeting.")
        + P("We thank you for the time you have worked with Surrey Immigration Consultancy and wish you the best for the future.")
        + f'<p style="margin:16px 0 22px;font-size:13px;">Yours sincerely,<br><b>Mannveer Singh</b><br>CRM Administration<br>'
          f'<span style="color:{GREY};">On behalf of the Management, Surrey Immigration Consultancy</span></p>')
    # ---- annexure: the full report of the period
    ann = (f'<div style="font-size:12px;font-weight:800;letter-spacing:1.5px;color:{GREY};text-transform:uppercase;margin:0 0 4px;">Annexure</div>'
           + h(f'Performance report: {E(r["start_label"])} to {E(r["deadline_label"])}')
           + _stats([(r["target"], "Target", DEEP), (r["done"], "Retained", RED), (r["short"], "Short", RED), (f'{r["zero_days"]}/{r["work_days"]}', "Days with 0 retained", RED)])
           + (f'<div style="margin-top:12px;font-weight:800;color:{DEEP};">Leads in {E(m["month"])}</div>'
              + _stats([(m["received"], "Received", DEEP), (m["cold"], "Marked cold", AMBER), (m["clients"], "Became clients", GREEN), (m["pending"], "Still open", RED)]) if m else ""))
    body += section(f'<div style="border-top:2px solid {LINE};padding-top:16px;">{ann}</div>')
    tr = ""
    for i, x in enumerate(me["days"]):
        if not x["present"]:
            cells = f'<td colspan="6" align="center" style="padding:8px 4px;border-bottom:1px solid {LINE};color:{GREY};">{E(x["status"] or "Absent")}</td>'
        else:
            z = lambda n: f'<b style="color:{RED};">0</b>' if not n else n
            cells = (TD_(f'{E(x["in"] or "–")}<br>{E(x["out"] or "–")}', x="font-size:11px;") + TD_(x["leads"]) + TD_(z(x["calls"])) + TD_(z(x["notes"]))
                     + TD_(z(x["hours"])) + TD_(z(x["retained"])))
        tr += (f'<tr style="background:{SOFT if i % 2 else "#fff"};">' + TD_(f'{E(x["day"])}<br><span style="font-weight:400;color:{GREY};font-size:11px;">{E(x["date"])}</span>', "left", "padding-left:8px;font-weight:600;") + cells + '</tr>')
    tr += (f'<tr style="background:#FDF1F1;font-weight:800;">' + TD_("Total", "left", "padding-left:8px;") + TD_("") + TD_(me["leads"]) + TD_(me["calls"]) + TD_(me["notes"])
           + TD_(sum(x["hours"] for x in me["days"])) + TD_(me["retained"]) + '</tr>')
    body += section(h("Daily work")
                    + _table(TH_("Day", "left") + TH_("In / Out") + TH_("Leads") + TH_("Calls") + TH_("Notes") + TH_("CRM hours") + TH_("Retained"), tr)
                    + f'<p style="margin:6px 0 0;font-size:11px;color:{GREY};">CRM hours = hours of the day in which work was saved in Zoho CRM (leads, notes, calls, tasks, deals).</p>')
    comp = [("Calls per day", me["calls_pd"], team.get("calls_pd")), ("Notes per day", me["notes_pd"], team.get("notes_pd")), ("CRM hours per day", me["hours_pd"], team.get("hours_pd"))]
    if me.get("forms") is not None:
        comp.append(("Zoho Forms entries", me["forms"], team.get("forms")))
    tr = "".join(f'<tr style="background:{SOFT if i % 2 else "#fff"};">' + TD_(a, "left", "padding-left:8px;font-weight:600;")
                 + TD_(f'<b style="color:{RED if c is not None and b < 0.85 * c else DEEP};">{b}</b>') + TD_("–" if c is None else c) + '</tr>' for i, (a, b, c) in enumerate(comp))
    body += section(h("Time and activity compared with the team") + _table(TH_("Present days only", "left") + TH_("You") + TH_("Rest of the team"), tr, "tbl")
                    + f'<div style="height:10px;"></div>' + alert(v["verdict"]) + '<div style="height:16px;"></div>')
    return shell("Notice of Termination", f'{name} · {E(d["date_label"])}', body)


def branch_termination(t, manager):
    """Card in the branch report (Mannveer, 21 Dec 2026: say clearly that the person is terminated; never name Mannveer as approver).
    t: {name, sent, result, review, month}"""
    r, v = t["result"], t["review"]
    first = E(t["name"].split()[0])
    letter = (f"The official termination letter was sent to {first} today." if t["sent"] else
              "The official termination letter is waiting for management approval and will be sent separately.")
    return section(h(f'Termination – {E(t["name"])}', RED) + alert(
        f'{badge("TERMINATED – WARNING 4", "final")}<br><b style="font-size:14.5px;">{E(t["name"])} is terminated.</b> {letter}<br>'
        f'Target: {r["done"]} of {r["target"]} retained, {r["short"]} short. '
        f'In this period: {v["me"]["calls_pd"]} calls, {v["me"]["notes_pd"]} notes and {v["me"]["hours_pd"]} CRM hours per present day'
        + (f' (rest of the team: {v["team"]["calls_pd"]}, {v["team"]["notes_pd"]} and {v["team"]["hours_pd"]})' if v["team"].get("calls_pd") is not None else "") + f'.<br>{v["about"]}')
        + '<div style="height:10px;"></div>'
        + numbered([f"<b>Meet {first} today, in private.</b> Inform {first} of the decision, go through the report and stay respectful.",
                    "<b>Confirm the last working day and the handover.</b>",
                    "<b>Take over every pending lead, open deal and client document today</b> and assign them to another counselor, so that no client is lost.",
                    "<b>Reply to this email today</b> with a short summary of the meeting and who now handles the clients."]))
