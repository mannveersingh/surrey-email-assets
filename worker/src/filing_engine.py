"""Email template for the India FILING DEPARTMENT (10:00 AM daily report + 4:00 PM reminder).
Built from the same pieces as every other Surrey email (shell, kpis, attendance block, weekly look), so it carries the
same red brand, header and weekly theme. Data comes from filing.py; see that file for every rule.
"""
from email_engine import (E, CRM_BASE, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT, PINK,
                          shell, kpis, h, section, badge, alert, numbered, attendance_block, _medal, multi_app_time)
from filing import inr

SIGN = ('<p style="margin:10px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br>'
        f'<span style="color:{GREY};">CRM Administration · Surrey Immigration Consultancy</span></p>')


def _k(x):
    """Short amount for the small KPI cards (fits a phone): ₹45K / ₹3.1L. Exact amounts are shown below."""
    x = float(x or 0)
    if x >= 100000:
        return f"₹{x/100000:.1f}L".replace(".0L", "L")
    if x >= 1000:
        k = x / 1000
        return f"₹{k:.0f}K" if abs(k - round(k)) < 0.05 else f"₹{k:.1f}K"
    return inr(x)


def _url(rid):
    return f"{CRM_BASE}Deals/{rid}"


def _bar(pct, col, hgt=14):
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
            f'<td style="background:#EFE3E4;border-radius:8px;height:{hgt}px;font-size:0;line-height:0;">'
            f'<div style="width:{max(2, min(int(pct), 100))}%;background:{col};height:{hgt}px;border-radius:8px;"></div></td></tr></table>')


def _phone(p):
    if not p:
        return f'<span style="color:{GREY};">no number in CRM</span>'
    tel = "".join(c for c in p if c.isdigit() or c == "+")
    return f'<a href="tel:{E(tel)}" style="color:{DEEP};font-weight:700;text-decoration:none;white-space:nowrap;">📞 {E(p)}</a>'


def _open(rid, text="Open →"):
    return f'<a href="{E(_url(rid))}" style="display:inline-block;background:{RED};color:#fff;font-weight:700;font-size:11.5px;padding:6px 8px;border-radius:6px;text-decoration:none;white-space:nowrap;">{text}</a>'


def _stage(s):
    col = {"Second Payment Request": RED, "Application in process": AMBER, "Caseworker Assigned": DEEP}.get(s, GREY)
    return f'<span style="display:inline-block;background:{col}14;color:{col};border:1px solid {col}55;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:999px;white-space:nowrap;">{E(s or "–")}</span>'


def _deal_table(rows, cols, more=0, risk=False):
    """rows: list of dicts with deal,id,group,phone,stage,…  cols: list of (label, fn(row)->html)."""
    th = "".join(f'<td style="padding:8px 6px;font-weight:700;">{c}</td>' for c, _ in cols)
    tr = ""
    for i, r in enumerate(rows):
        bg = "#FFF4F4" if risk else (SOFT if i % 2 else "#fff")
        tr += f'<tr style="background:{bg};">' + "".join(
            f'<td valign="middle" style="padding:8px 6px;border-bottom:1px solid {LINE};">{fn(r)}</td>' for _, fn in cols) + '</tr>'
    if more:
        tr += f'<tr><td colspan="{len(cols)}" style="padding:9px 8px;color:{GREY};font-size:12px;">+ {more} more in Zoho CRM</td></tr>'
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:12.5px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">'
            f'<tr style="{GRAD}color:#fff;">{th}</tr>{tr}</table>')


def _deal_cell(r):
    return (f'<a href="{E(_url(r["id"]))}" style="color:{DARK_LINK};font-weight:700;text-decoration:none;">{E(r["deal"])}</a>'
            f'<div style="font-size:11px;color:{GREY};margin-top:2px;">Group code <b style="color:{DEEP};">{E(r.get("group") or "–")}</b></div>')


DARK_LINK = "#1F2937"


def _deal_full(r):
    """Deal name + group code + phone + stage in one cell, so every table has max 3 columns (fits a 360 px phone)."""
    return (_deal_cell(r) +
            (f'<div style="font-size:12px;margin-top:3px;">{_phone(r.get("phone"))}</div>' if "phone" in r else "") +
            (f'<div style="margin-top:4px;">{_stage(r.get("stage"))}</div>' if r.get("stage") else ""))


def _hero(d):
    """Big result card: well done (green medal) or serious miss (red)."""
    tg, got = d["daily_target"], d["collected"]
    pct = 100 * got / tg if tg else 0
    if d["met"]:
        return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-radius:14px;background-color:#0E7A3A;'
                f'background-image:linear-gradient(135deg,#065F2C 0%,#15803D 55%,#22A355 100%);"><tr><td align="center" style="padding:22px 18px;{FONT}color:#fff;">'
                + _medal("🏆", "#FDE68A", "#D97706", 86) +
                f'<div style="font-size:12px;letter-spacing:2px;font-weight:800;margin-top:12px;color:#D1FAE5;">DAILY TARGET ACHIEVED</div>'
                f'<div style="font-size:34px;font-weight:900;margin:4px 0;">{inr(got)}</div>'
                f'<div style="font-size:13px;color:#ECFDF5;">collected against your daily target of <b>{inr(tg)}</b> · {pct:.0f}%</div>'
                f'<div style="font-size:15px;font-weight:800;margin-top:10px;">Well done, {E(d["user"]["first_name"])}! Keep this standard every day. 👏</div>'
                f'</td></tr></table>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-radius:14px;border:2px solid {RED};background:#FDF2F2;">'
            f'<tr><td style="padding:18px 18px;{FONT}">'
            f'<div style="font-size:12px;letter-spacing:2px;font-weight:800;color:{RED};">⚠️ SERIOUS MISS – DAILY COLLECTION TARGET NOT MET</div>'
            f'<div style="margin:6px 0 4px;"><span style="font-size:32px;font-weight:900;color:{RED};">{inr(got)}</span>'
            f'<span style="font-size:15px;color:{GREY};font-weight:700;"> / {inr(tg)}</span> '
            f'<span style="font-size:12px;font-weight:800;color:{RED};">{pct:.0f}%</span></div>'
            + _bar(pct, RED) +
            f'<p style="margin:10px 0 0;font-size:13.5px;line-height:1.65;color:#374151;">You were <b style="color:{RED};">{inr(d["shortfall"])} short</b> '
            f'of the daily target. This is recorded as a <b>serious miss</b>. Repeated serious misses will be treated as warnings. '
            f'Use the client list below to collect the second payments that are due.</p></td></tr></table>')


def _month(d):
    """Target-period card (name kept): e.g. 11–20 Dec 2026, ₹5,28,000."""
    if not d.get("period"):
        return ""
    P = d["period"]
    tg, mtd, pend = d["monthly_target"], d["mtd"], d["month_pending"]
    pct = 100 * mtd / tg if tg else 0
    col = GREEN if pend <= 0 else (AMBER if pct >= 50 else RED)
    cell = lambda v, l, c: (f'<td align="center" style="padding:10px 4px;background:#fff;border:1px solid {LINE};border-radius:8px;{FONT}">'
                            f'<div style="font-size:17px;font-weight:800;color:{c};">{v}</div><div style="font-size:10.5px;color:{GREY};margin-top:2px;">{l}</div></td>')
    stats = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="6" style="table-layout:fixed;margin-top:10px;"><tr>'
             + cell(_k(mtd), f"Collected since {P['start']}", GREEN if mtd else GREY) + cell(_k(pend), "Still pending", RED if pend else GREEN)
             + cell(str(d["days_left"]), "Working days left", DEEP) + cell(_k(d["per_day_needed"]), "Needed per day now", RED if d["per_day_needed"] > d["daily_target"] else DEEP)
             + '</tr></table>')
    note = ("Target reached for this period – every extra rupee now is a bonus for the team. Excellent work." if pend <= 0 else
            ("The target period ends today. " if not d["days_left"] else
             f'To reach {inr(tg)} by {E(P["end"])} you now need <b>{inr(d["per_day_needed"])} per working day</b>'
            + (f' – more than the normal {inr(d["daily_target"])}, because earlier days were short.' if d["per_day_needed"] > d["daily_target"] else '.')))
    return (h(f"📅 Target period {E(P['label'])} – {inr(tg)}") +
            f'<p style="margin:0 0 8px;font-size:13px;color:#374151;">Your target: <b>{inr(tg)}</b> in second payments from '
            f'<b>{E(P["start"])}</b> to <b>{E(P["end"])}</b> ({P["days"]} working days) = <b>{inr(d["daily_target"])} every working day</b>.</p>' +
            f'<div><span style="font-size:26px;font-weight:900;color:{col};">{inr(mtd)}</span>'
            f'<span style="font-size:15px;color:{GREY};font-weight:700;"> / {inr(tg)}</span> '
            f'<span style="font-size:12px;font-weight:800;color:{col};">{pct:.0f}%</span></div>'
            + _bar(pct, col, 12) + stats + f'<p style="margin:8px 0 0;font-size:13px;color:#374151;">{note}</p>')


def _trend(d):
    t, tg = d["trend"], d["daily_target"]
    mx = max([x["amount"] for x in t] + [tg, 1])
    cols = ""
    for x in t:
        last = x is t[-1]
        ok = x["amount"] >= tg
        hgt = max(4, round(110 * x["amount"] / mx))
        col = GREEN if ok else (RED if last else "#E8A0A8")
        lab = inr(x["amount"]).replace("₹", "") if x["amount"] else "0"
        cols += (f'<td valign="bottom" align="center" style="padding:0 3px;{FONT}">'
                 f'<div style="font-size:10px;font-weight:800;color:{col if x["amount"] else GREY};white-space:nowrap;">{lab}</div>'
                 f'<div style="height:{hgt}px;background:{col};border-radius:5px 5px 0 0;font-size:0;line-height:0;">&nbsp;</div>'
                 f'<div style="border-top:2px solid {DEEP if last else LINE};padding-top:4px;">'
                 f'<div style="font-size:11px;font-weight:800;color:{DEEP if last else DARK_LINK};">{E(x["day"])}{" ✓" if ok else ""}</div>'
                 f'<div style="font-size:10px;color:{GREY};">{E(x["date"])}</div></div></td>')
    hit = sum(1 for x in t if x["amount"] >= tg)
    return (h("📊 Your last 6 working days – second payment collected") +
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;height:150px;"><tr>{cols}</tr></table>'
            f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};"><span style="color:{GREEN};font-weight:800;">■</span> target met ({inr(tg)}+) &nbsp; '
            f'<span style="color:#E8A0A8;font-weight:800;">■</span> below target &nbsp;·&nbsp; Target met on <b>{hit} of 6</b> days · '
            f'6-day total <b>{inr(sum(x["amount"] for x in t))}</b></p>')


def filing_email(d):
    u, four = d["user"], d["mode"] == "4pm"
    tg = d["daily_target"]
    nm = len(d["misses"])
    body = kpis([(_k(d["collected"]), "Collected today so far" if four else "Collected yesterday", GREEN if d["met"] else RED),
                 (_k(tg), "Daily target", DEEP),
                 (_k(d["mtd"]), f"Collected since {d['period']['start']}" if d.get("period") else "Collected", GREEN if d["mtd"] else GREY),
                 (_k(d["month_pending"]) if d.get("period") else "–", f"Pending of {_k(d['monthly_target'])} target" if d.get("period") else "No target period", RED if d["month_pending"] else GREEN),
                 (str(nm), "Serious misses (24 h stage)", RED if nm else GREEN)])

    if four:
        need = max(0.0, tg - d["collected"])
        intro = (f'This is your <b>4:00 PM check</b>. You have collected <b>{inr(d["collected"])}</b> in second payments today. '
                 + (f'You still need <b style="color:{RED};">{inr(need)}</b> before the end of the day to reach {inr(tg)}.' if need else
                    'You have already reached today\'s target – well done. Keep collecting.')
                 + (f' You also have <b style="color:{RED};">{nm} deal{"s" if nm != 1 else ""}</b> past the 24-hour stage limit – fix them before you leave.' if nm else ''))
    else:
        intro = (f'Here is your filing report for <b>{E(d["date_label"])}</b>: your attendance, the second payments you collected, '
                 f'your daily target and your target for this period, the clients to call today and the deals that need a stage update.')
    body += section(f'<p style="margin:0 0 12px;">Hi <b>{E(u["first_name"])}</b>,</p><p style="margin:0 0 14px;">{intro}</p>'
                    + (_hero(d) if not four else ""))
    if four:
        pct = 100 * d["collected"] / tg if tg else 0
        col = GREEN if d["met"] else RED
        body += section(h("💰 Today's collection so far") +
                        f'<div><span style="font-size:30px;font-weight:900;color:{col};">{inr(d["collected"])}</span>'
                        f'<span style="font-size:15px;color:{GREY};font-weight:700;"> / {inr(tg)}</span> '
                        f'<span style="font-size:12px;font-weight:800;color:{col};">{pct:.0f}%</span></div>' + _bar(pct, col)
                        + (alert(f'<b style="color:{RED};">If today ends below {inr(tg)}, it will be recorded as a serious miss in tomorrow\'s 10 AM report.</b> '
                                 f'Call the clients below now.') if not d["met"] else alert("<b>Daily target achieved – well done.</b>", "green")))
    a = d.get("attendance") or {"status": "Not found", "first_in": "", "last_out": "", "worked": ""}
    miss = not a.get("first_in") or not a.get("last_out")
    if four:          # Mannveer 14 Dec: no attendance in the 4 PM email
        a = None
    rule = (f'<b style="color:{RED};">Check-in and check-out in Zoho People are compulsory every working day – no exceptions.</b> '
            + ('A missing record counts as a serious miss, and repeated misses will be reported to management. '
               'It takes ten seconds – check in when you arrive and check out before you leave, and your hard work is counted.' if miss else
               'Thank you for recording both times correctly – keep doing it every day.'))
    if a is not None:
        body += section(attendance_block(a, strict=True) + '<div style="height:10px;"></div>' + alert(rule, "red" if miss else "green"))

    if d["collections"]:
        cols = [("Client", lambda r: _deal_cell(r) + f'<div style="margin-top:4px;">{_stage(r["stage"])}</div>'),
                ("Amount", lambda r: f'<b style="color:{GREEN};white-space:nowrap;">{inr(r["amount"])}</b>'), ("", lambda r: _open(r["id"], "Open →"))]
        body += section(h(f"✅ Second payments collected {'today' if four else 'yesterday'} ({len(d['collections'])})", GREEN)
                        + _deal_table(d["collections"], cols))
    else:
        body += section(h(f"✅ Second payments collected {'today' if four else 'yesterday'}", RED) +
                        f'<p style="margin:0;font-size:13px;color:{RED};font-weight:700;">No second payment was confirmed on your deals {"yet today" if four else "on this day"}.</p>')
    if d["other_currency"]:
        body += section(f'<p style="margin:0;font-size:12px;color:{GREY};">Also confirmed in another currency (not added to the ₹ total): '
                        + ", ".join(f'{E(x["deal"])} – {E(str(round(x["amount"])))} {E(x["currency"])}' for x in d["other_currency"]) + '</p>', "4px 28px 6px")

    if not four:
        body += section(_month(d))
        body += section(_trend(d))

    # 4 PM: serious misses still open – clear now or they become a warning tomorrow (Mannveer 14 Dec)
    if four:
        open_ = d["misses"]
        if open_ or not d["met"]:
            parts = []
            if open_:
                parts.append(f'<b>{len(open_)} deal{"s are" if len(open_) != 1 else " is"} still past the 24-hour stage limit</b> after this reminder '
                             f'(list below)')
            if not d["met"]:
                parts.append(f'<b>{inr(max(0.0, d["daily_target"] - d["collected"]))} still missing</b> from today\'s collection target')
            body += section(h("⛔ Serious misses still open after this reminder", RED) + alert(
                " and ".join(parts) + '. <b style="color:' + RED + ';">Clear them as soon as possible today. Anything still open in '
                'tomorrow\'s 10 AM report will be recorded as a WARNING.</b> You can still fix it – call the clients now and update CRM.'))
        else:
            body += section(h("⛔ Serious misses", GREEN) + alert("<b>No serious miss open right now – well done. Keep it this way until you leave.</b>", "green"))

    # 10 AM: misses that were already listed in yesterday's 4 PM reminder = warning
    if not four and d.get("warned"):
        body += section(h(f"⚠️ WARNING – {len(d['warned'])} deal{'s' if len(d['warned']) != 1 else ''} not cleared after the 4 PM reminder", RED) +
                        alert('These deals were listed in your 4 PM reminder and were still not moved. <b>This is recorded as a warning.</b> '
                              'Move them to Document Request first thing today.'))

    # how to reach the target – exact clients
    if d["need"] > 0:
        P_ = d["plan"]
        if P_:
            cols = [("Client", _deal_full),
                    ("NOC balance", lambda r: f'<b style="color:{GREEN};white-space:nowrap;">{inr(r["amount"])}</b>'), ("", lambda r: _open(r["id"], "Open →"))]
            enough = d["plan_total"] >= d["need"]
            body += section(h(f"🧭 Your plan: how to collect {inr(d['need'])} {'before you leave' if four else 'today'}") +
                            f'<p style="margin:0 0 10px;font-size:13.5px;line-height:1.6;color:#374151;">'
                            + (f'Collect from these <b>{len(P_)} client{"s" if len(P_) != 1 else ""}</b> and you reach <b>{inr(d["plan_total"])}</b> – '
                               f'enough for {"the rest of today" if four else "today’s target"}. Call them first, in this order, and confirm the payment in CRM the same day.'
                               if enough else
                               f'All your open balances together are <b>{inr(d["plan_total"])}</b> – less than you need. Call every client below today, '
                               f'and move clients waiting at <b>Application in process</b> forward so their second payment becomes due.')
                            + '</p>' + _deal_table(P_, cols))
        else:
            body += section(h("🧭 Your plan to reach the target", RED) + alert(
                '<b>You have no client with an NOC balance due at Second Payment Request or Application in process.</b> '
                'Move your active files forward (documents → forms → application) so second payments become due, and make sure '
                'the NOC balance is filled in on every deal.'))

    # where to collect
    O = d["opportunities"]
    if O:
        cols = [("Client", _deal_full),
                ("NOC balance due", lambda r: f'<b style="white-space:nowrap;">{inr(r["amount"])}</b>'),
                ("", lambda r: _open(r["id"]))]
        due = sum(r["amount"] for r in O)
        body += section(h(f"🎯 Collect from these clients {'before you leave' if four else 'today'} ({len(O)})") +
                        f'<p style="margin:0 0 10px;font-size:13px;color:#374151;">Open deals at <b>Second Payment Request</b> or <b>Application in process</b> '
                        f'with an <b>NOC balance</b> still due' + (f' – <b>{inr(due)}</b> in total.' if due else '.') +
                        ' Start with <b>Second Payment Request</b>.</p>' + _deal_table(O[:15], cols, max(0, len(O) - 15)))
    else:
        body += section(h("🎯 Collect from these clients") + f'<p style="margin:0;font-size:13px;color:{GREY};">No open deal at Second Payment Request or Application in process with an NOC balance due. Hold deals are not counted.</p>')

    # 24-hour stage rule
    rule = ('Every deal assigned to you must be contacted and moved to <b>Document Request</b> (or a later stage) '
            '<b>within 24 hours</b> of being assigned.')
    if d["misses"]:
        cols = [("Client", _deal_full),
                ("Assigned", lambda r: f'<span>{E(r["assigned"])}</span><div style="font-size:11px;color:{RED};font-weight:800;">{r["hours"]} h ago</div>'
                 + (f'<div style="margin-top:3px;"><span style="background:{RED};color:#fff;font-size:10px;font-weight:800;padding:2px 6px;border-radius:4px;">WARNING</span></div>' if r["id"] in (d.get("warned") or []) else "")),
                ("", lambda r: _open(r["id"], "Update →"))]
        body += section(h(f"🚨 Serious miss – stage not updated within 24 hours ({len(d['misses'])})", RED) +
                        alert(f'<b style="color:{RED};">{rule}</b> These deals are still before Document Request after 24 hours. '
                              f'Call each client today, then change the stage in Zoho CRM.' + (' Each one is recorded as a serious miss.' if not four else '')) +
                        '<div style="height:10px;"></div>' + _deal_table(d["misses"][:20], cols, max(0, len(d["misses"]) - 20), risk=True))
    else:
        body += section(h("🚨 24-hour stage rule", GREEN) + f'<p style="margin:0;font-size:13px;color:{GREEN};font-weight:700;">✔ Every assigned deal was moved to Document Request or later within 24 hours.</p>')
    if d["due_soon"]:
        cols = [("Client", _deal_full),
                ("Time left", lambda r: f'<b style="color:{AMBER};white-space:nowrap;">{r["hours_left"]} h left</b>'),
                ("", lambda r: _open(r["id"], "Update →"))]
        body += section(h(f"⏳ Newly assigned – move to Document Request before 24 hours ({len(d['due_soon'])})", AMBER) +
                        _deal_table(d["due_soon"][:15], cols, max(0, len(d["due_soon"]) - 15)))

    # time in Zoho apps
    t = {"tz": "India time", "apps": d["apps"]}
    track = multi_app_time(t).replace("CRM updates, notes, calls and deals, and Zoho Sign agreements sent", "CRM deal and contact updates, notes, calls and tasks, and Zoho Forms entries you submitted")
    body += section(h("⏱ Your time across Zoho apps – CRM · Forms · WorkDrive") +
                    f'<p style="margin:0 0 10px;font-size:13px;color:#374151;">Your work in Zoho is tracked every day. '
                    f'Save your work in CRM as you go – updates that are not saved do not count.</p>' + track)

    # update every field
    G = d["gaps"]
    gap_txt = ('<b>Update every field on every deal.</b> Stage, NOC balance, second payment amount, payment confirmation and date, '
               'payment currency, group code and the client’s phone must always be correct in Zoho CRM. '
               'This email is built only from CRM – if a field is empty or wrong, your work and your collection do not show.')
    if G:
        cols = [("Deal", lambda r: f'<a href="{E(_url(r["id"]))}" style="color:{DARK_LINK};font-weight:700;text-decoration:none;">{E(r["deal"])}</a>'),
                ("Empty fields", lambda r: f'<span style="color:{RED};font-weight:700;">{E(", ".join(r["missing"]))}</span>'),
                ("", lambda r: _open(r["id"], "Fill →"))]
        body += section(h(f"📝 Fill in the missing fields ({len(G)} deal{'s' if len(G) != 1 else ''})", RED) + alert(gap_txt)
                        + '<div style="height:10px;"></div>' + _deal_table(G[:15], cols, max(0, len(G) - 15)))
    else:
        body += section(h("📝 Deal fields", GREEN) + alert(gap_txt + ' <b>Your open deals have no empty key fields – well done.</b>', "green"))

    todo = [f"Collect at least <b>{inr(tg)}</b> in confirmed second payments today" +
            (f" (to stay on pace for the period target you need <b>{inr(d['per_day_needed'])}</b>)." if d["per_day_needed"] > tg else "."),
            "Call every client in the <b>Second Payment Request</b> list first, then <b>Application in process</b>.",
            "Check in and check out in Zoho People – it is compulsory every day.",
            "Make sure every payment received has <b>Second Payment Confirmation = Yes</b> and the confirmation date in CRM – only confirmed payments count.",
            "Move every newly assigned deal to <b>Document Request</b> within 24 hours.",
            "Keep every field on every deal up to date (NOC balance, stage, payment details, group code, phone)."]
    body += section(h("✅ What to do today") + numbered(todo))
    body += section(f'<p style="margin:0;font-size:13px;color:#374151;">If anything here is wrong (for example a payment received but not yet confirmed in CRM), '
                    f'reply to this email today and it will be corrected.</p>' + SIGN, "6px 28px 4px")
    title = "Filing 4 PM Reminder" if four else "Filing Daily Report"
    sub = f'{E(u["full_name"])} · {E(d["date_label"])}'
    return _fit(shell(title, sub, body))


def _fit(html):
    """Zoho Mail strips the @media rules, so make the base layout fit a 360 px phone on its own (13 Dec 2026)."""
    for a, b in (("padding:22px 28px 6px", "padding:22px 14px 6px"), ("padding:6px 28px 4px", "padding:6px 14px 4px"),
                 ("padding:4px 28px 6px", "padding:4px 14px 6px"),
                 ('class="n" style="font-size:24px;', 'class="n" style="font-size:16px;'),           # KPI numbers fit 5 per row
                 ('margin:0 0.8% 10px;background:#fff;border:1px solid', 'margin:0 0.5% 10px;background:#fff;border:1px solid'),
                 ("border-radius:10px;padding:14px 6px 12px;", "border-radius:10px;padding:12px 2px 10px;")):
        html = html.replace(a, b)
    return html
