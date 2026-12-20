"""Templates for the result day (runbook 12.9): Result Day Notice (branch manager, 9:30 AM), termination letter, and the
termination card in the branch report. Numbers come from result_day.py / run.py; nothing is calculated here."""
from email_engine import (E, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT, shell, h, section, badge, alert,
                          numbered, ladder, graphic, _stats, _deal_rows)

SIGN = (f'<p style="margin:14px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br><span style="color:{GREY};">CRM Administration · '
        f'Surrey Immigration Consultancy</span></p>')
TH_ = lambda t, a="center": f'<td align="{a}" style="padding:8px 4px;font-weight:700;">{t}</td>'
TD_ = lambda t, a="center", x="": f'<td align="{a}" style="padding:8px 4px;border-bottom:1px solid {LINE};{x}">{t}</td>'


def _table(head, rows, cls="tbl tbw"):
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="{cls}" style="font-size:12px;border:1px solid {LINE};'
            f'border-collapse:separate;border-radius:8px;overflow:hidden;"><tr style="{GRAD}color:#fff;">{head}</tr>{rows}</table>')


def notice_email(d):
    """9:30 AM on the result day. d: {manager, branch, date_label, until, at, deadline_label, rows[{name, target, done, waiting}], requests[]}"""
    rows = sorted(d["rows"], key=lambda r: r["done"] / max(1, r["target"]))
    tr = ""
    for i, r in enumerate(rows):
        need = max(0, r["target"] - r["done"])
        st = (f'<b style="color:{GREEN};">Complete</b>' if not need else
              f'<b style="color:{AMBER};">Confirm payments</b>' if r["waiting"] >= need else f'<b style="color:{RED};">{need} more needed</b>')
        tr += (f'<tr style="background:{SOFT if i % 2 else "#fff"};">' + TD_(E(r["name"]), "left", "padding-left:8px;font-weight:600;") + TD_(r["target"])
               + TD_(f'<b>{r["done"]}</b>') + TD_(r["waiting"] or "–", x=f"color:{AMBER};font-weight:700;") + TD_(st, "left") + '</tr>')
    tt, td = sum(r["target"] for r in rows), sum(r["done"] for r in rows)
    body = section(
        f'<p style="margin:0 0 12px;">Dear <b>{E(d["manager"])}</b>,</p>' + graphic("result-day", f'Payments until {d["until"]} – result at {d["at"]}')
        + f'<p style="margin:0 0 14px;">Today is the result day for the <b>{E(d["deadline_label"])}</b> retainment target. '
          f'Please tell your team now: <b>they have time until {E(d["until"])}</b> to complete all payments and update the CRM. '
          f'<b>The result is announced at {E(d["at"])}.</b></p>'
        + alert(f'<b style="color:{RED};font-size:14px;">📣 Message for your team</b><br>“You have time until <b>{E(d["until"])}</b> to complete all your payments '
                f'and update the CRM. The target result is announced at <b>{E(d["at"])}</b>. If you have any problem, come to me now.”'))
    body += section(h("🎯 Where each person stands now") + f'<p style="margin:0 0 10px;font-size:13px;">Team: <b>{td}</b> of <b>{tt}</b> retained.</p>'
                    + _table(TH_("Team member", "left") + TH_("Target") + TH_("Retained") + TH_("Waiting confirm.") + TH_("Status", "left"), tr))
    body += section(h("✅ What to do before " + E(d["until"])) + numbered([
        "<b>Speak with each person who is still short.</b> Ask which client can pay this morning and join the call if it helps.",
        "<b>Ask the accounts department to confirm every waiting payment.</b> A payment counts only when Initial Payment Confirmation is Yes and the Date Confirmation is filled.",
        "<b>Check the CRM is up to date:</b> Counselor Owner, payment request, call notes and lead status."]))
    if d.get("requests"):
        body += section(h(f"💳 Payments waiting for confirmation ({len(d['requests'])})", AMBER)
                        + _deal_rows([dict(x, name=f'{x["name"]} – {x["who"]}' if x.get("who") else x["name"]) for x in d["requests"]]))
    body += section(f'<p style="margin:0;font-size:13px;">At {E(d["at"])} your team receives the result, and you receive your full branch report with the result '
                    f'of every person.</p>' + SIGN)
    return shell(f"Result Day Notice – {d['branch']}", E(d["date_label"]), body, 680)


def termination_email(d):
    """d: {full_name, first_name, manager, date_label, result{...}, month{...}, review{me, team, mistakes[], verdict}}"""
    r, m, v = d["result"], d.get("month"), d["review"]
    me, team = v["me"], v["team"]
    body = section(
        f'<p style="margin:0 0 12px;"><b>{E(d["full_name"])}</b>,</p>'
        f'<p style="margin:0 0 12px;">You did not complete your retainment target for <b>{E(r["deadline_label"])}</b>. With this result you have reached '
        f'<b style="color:{RED};">Warning 4, the final warning level</b>.</p>'
        + alert(f'{badge("NOTICE OF TERMINATION", "final")}<br><span style="font-size:14.5px;"><b>Because of Warning 4, your employment with Surrey Immigration '
                f'Consultancy is terminated.</b></span><br>Meet <b>{E(d["manager"])} (branch manager) immediately</b>. {E(d["manager"])} will explain the next steps, '
                f'your last working day and the handover of your clients.')
        + ladder(4))
    body += section(h("🎯 Your target result")
                    + _stats([(r["target"], "Target", DEEP), (r["done"], "Retained", RED), (r["short"], "Short", RED), (f'{r["zero_days"]}/{r["work_days"]}', "Days with 0 retained", RED)])
                    + f'<div style="font-size:12px;color:{GREY};">{E(r["start_label"])} – {E(r["deadline_label"])}</div>'
                    + (f'<div style="margin-top:12px;font-weight:800;color:{DEEP};">📥 Your leads in {E(m["month"])}</div>'
                       + _stats([(m["received"], "Received", DEEP), (m["cold"], "Marked cold", AMBER), (m["clients"], "Became clients", GREEN), (m["pending"], "Still pending", RED)]) if m else ""))
    body += section(h("❌ What was not completed", RED) + numbered(v["mistakes"]))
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
    body += section(h(f'📅 Your work from {E(r["start_label"])} to {E(r["deadline_label"])}')
                    + _table(TH_("Day", "left") + TH_("In / Out") + TH_("Leads") + TH_("Calls") + TH_("Notes") + TH_("CRM hours") + TH_("Retained"), tr)
                    + f'<p style="margin:6px 0 0;font-size:11px;color:{GREY};">CRM hours = hours of the day in which work was saved in Zoho CRM (leads, notes, calls, tasks, deals).</p>')
    comp = [("Calls per day", me["calls_pd"], team.get("calls_pd")), ("Notes per day", me["notes_pd"], team.get("notes_pd")), ("CRM hours per day", me["hours_pd"], team.get("hours_pd"))]
    if me.get("forms") is not None:
        comp.append(("Zoho Forms entries", me["forms"], team.get("forms")))
    tr = "".join(f'<tr style="background:{SOFT if i % 2 else "#fff"};">' + TD_(a, "left", "padding-left:8px;font-weight:600;")
                 + TD_(f'<b style="color:{RED if c is not None and b < 0.85 * c else DEEP};">{b}</b>') + TD_("–" if c is None else c) + '</tr>' for i, (a, b, c) in enumerate(comp))
    body += section(h("⏱ Your time and activity") + _table(TH_("Present days only", "left") + TH_("You") + TH_("Rest of the team"), tr, "tbl")
                    + f'<div style="height:10px;"></div>' + alert(v["verdict"]))
    body += section(h("📌 What you must do now") + numbered([
        f'<b>Meet {E(d["manager"])} immediately.</b>',
        f'<b>Hand over all your work to {E(d["manager"])}:</b> pending leads, open deals, client documents and follow-up dates.',
        "<b>Update the last notes in CRM today</b>, so no client waits for an answer.",
        "If any number in this email is not correct, reply to this email today and show it to " + E(d["manager"]) + "."])
        + SIGN)
    return shell("Notice of Termination", f'{E(d["full_name"])} · {E(d["date_label"])}', body)


def branch_termination(t, manager):
    """Card in the branch report: who received the termination notice and how to run the meeting. t: {name, sent, result, review, month}"""
    r, v = t["result"], t["review"]
    head = ("The termination notice was sent to this person today." if t["sent"] else
            "The termination letter is waiting for Mannveer's approval. It has not been sent to this person yet.")
    return section(h(f'🛑 Warning 4 – {E(t["name"])}', RED) + alert(
        f'{badge("TERMINATION NOTICE SENT" if t["sent"] else "WAITING FOR APPROVAL", "final")}<br><b>{head}</b><br>Target: {r["done"]} of {r["target"]} retained, {r["short"]} short. '
        f'In this period: {v["me"]["calls_pd"]} calls, {v["me"]["notes_pd"]} notes and {v["me"]["hours_pd"]} CRM hours per present day'
        + (f' (rest of the team: {v["team"]["calls_pd"]}, {v["team"]["notes_pd"]} and {v["team"]["hours_pd"]})' if v["team"].get("calls_pd") is not None else "") + f'.<br>{v["verdict"]}')
        + '<div style="height:10px;"></div>'
        + (numbered([f"<b>Meet {E(t['name'])} today, in private.</b> Go through the report, listen to the answer and stay respectful.",
                     "<b>Explain the next steps:</b> the last working day and the handover.",
                     "<b>Take over every pending lead, open deal and document today</b> and give them to another counselor, so no client is lost.",
                     "<b>Reply to this email today</b> with what was said in the meeting and who has the clients now."]) if t["sent"] else ""))
