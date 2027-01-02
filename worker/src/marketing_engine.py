"""Email template – MARKETING TEAM daily Sales Team Lead Report (17 Dec 2026). Data: marketing.py."""
from email_engine import (E, CRM_BASE, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT,
                          shell, kpis, h, section, alert)
from marketing import BR_ORDER
from filing_engine import _fit

SIGN = ('<p style="margin:10px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br>'
        f'<span style="color:{GREY};">CRM Administration · Surrey Immigration Consultancy</span></p>')
DARK = "#1F2937"


def _lead_url(i):
    return f"{CRM_BASE}Leads/{i}"


def _open(i, t="Open →"):
    return (f'<a href="{E(_lead_url(i))}" style="display:inline-block;background:{RED};color:#fff;font-weight:700;font-size:11.5px;'
            f'padding:6px 9px;border-radius:6px;text-decoration:none;white-space:nowrap;">{t}</a>')


def _tel(p):
    if not p:
        return f'<span style="color:{GREY};">no number</span>'
    t = "".join(c for c in p if c.isdigit() or c == "+")
    return f'<a href="tel:{E(t)}" style="color:{DEEP};font-weight:700;text-decoration:none;white-space:nowrap;">📞 {E(p)}</a>'


def _table(head, rows, aligns=None, scroll=False):
    """head: [labels]; rows: [[html cells]]. scroll=True → class tbl (scrolls sideways on a phone)."""
    aligns = aligns or ["left"] * len(head)
    th = "".join(f'<td align="{al}" style="padding:9px 6px;font-weight:700;font-size:11px;">{c}</td>' for c, al in zip(head, aligns))
    tr = ""
    for i, r in enumerate(rows):
        bg = SOFT if i % 2 else "#fff"
        tr += f'<tr style="background:{bg};">' + "".join(
            f'<td align="{al}" valign="middle" style="padding:8px 7px;border-bottom:1px solid {LINE};font-size:12.5px;">{c}</td>' for c, al in zip(r, aligns)) + "</tr>"
    cls = ' class="tbl"' if scroll else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"{cls} style="font-size:12.5px;border:1px solid {LINE};'
            f'border-radius:8px;border-collapse:separate;overflow:hidden;{FONT}"><tr style="{GRAD}color:#fff;">{th}</tr>{tr}</table>')


def _roi(v, best):
    col = GREEN if v >= 10 else (AMBER if v >= 5 else RED)
    crown = " 🏆" if best and v > 0 else ""
    return f'<b style="color:{col};white-space:nowrap;">{v:g}%{crown}</b>'


def _names(d):
    n = [E(x) for x in (d.get("watch_names") or ["Reema Rawalia", "Rakesh", "Boota Sidhu", "Mannveer Singh"])]
    return ", ".join(n[:-1]) + " or " + n[-1] if len(n) > 1 else "".join(n)


def marketing_email(d):
    tot = d["tot"]
    unt = d["untouched"]
    body = kpis([(str(d["created_all"]), "Leads created", DEEP),
                 (str(d["assigned_all"]), "Leads with team", DEEP),
                 (str(d["cold_all"]), "Marked cold", RED if d["cold_all"] else GREEN),
                 (str(d["ret_all"]), "Retained (paid)", GREEN if d["ret_all"] else GREY),
                 (str(len(unt)), "New leads untouched", RED if unt else GREEN)])
    body += section(f'<p style="margin:0 0 10px;">Hi <b>Marketing Team</b>,</p>'
                    f'<p style="margin:0;">Here is the sales team lead report for <b>{E(d["date_label"])}</b> – all three offices '
                    f'(Ludhiana, Karnal, Surrey/Canada), roles Counselor, OTC, Manager Canada Team, Sales Canada Team and Sales and Filings Coordinator.</p>'
                    f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};"><b>Leads with team</b> = new leads from yesterday that a team member owns now'
                    f' – includes {d.get("given_in", 0)} given to the team by others (e.g. marketing) and leaves out {d.get("moved_out", 0)} the team created '
                    f'that moved out (e.g. made cold → Reema).</p>')

    # 1. yesterday by office
    rows = []
    for br, name in BR_ORDER:
        t = tot[br]
        rows.append([f'<b>{E(name)}</b>', str(t["created"]), str(t["assigned"]),
                     f'<b style="color:{RED if t["cold"] else GREY};">{t["cold"]}</b>', f'<b style="color:{GREEN if t["ret"] else GREY};">{t["ret"]}</b>'])
    rows.append(['<b>All offices</b>', f'<b>{sum(t["created"] for t in tot.values())}</b>', f'<b>{sum(t["assigned"] for t in tot.values())}</b>',
                 f'<b>{sum(t["cold"] for t in tot.values())}</b>', f'<b>{d["ret_all"]}</b>'])
    body += section(h(f"📊 Yesterday by office – {E(d['date_label'])}") +
                    _table(["Office", "Created", "With team", "Cold", "Retained"], rows, ["left", "center", "center", "center", "center"]) +
                    f'<p style="margin:8px 0 0;font-size:11.5px;color:{GREY};">Created = leads created by the team. With team = new leads now owned by the team. '
                    f'Cold = leads the team set to Lead Type “Cold” (moved to Reema). Retained = paid (Initial Payment Confirmation = Yes).'
                    + (f' {d["cold_all"] - d["cold_team"]} cold lead(s) were set by staff outside these roles (included in the list below).' if d["cold_all"] > d["cold_team"] else "")
                    + '</p>')

    # untouched new leads on Reema / Rakesh / Boota / Mannveer
    if unt:
        r2 = [[f'<b>{E(u["lead"])}</b><div style="font-size:11.5px;margin-top:2px;">{_tel(u["phone"])}</div>',
               f'{E(u["owner"])}<div style="font-size:11px;color:{GREY};margin-top:2px;">{E(u["source"])} · {E(u["office"])} · {u["created"].strftime("%I:%M %p").lstrip("0") if u["created"] else ""}</div>',
               _open(u["id"])] for u in unt[:40]]
        body += section(h(f"🚨 New leads from yesterday with NO call and NO note ({len(unt)})", RED) +
                        alert(f'These leads were created yesterday and are still on <b>{_names(d)}</b> with no call and no note. '
                              '<b>Call them or assign them to the team today.</b>') + '<div style="height:10px;"></div>' +
                        _table(["Lead", "Owner · source", ""], r2) +
                        (f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};">+ {len(unt) - 40} more in Zoho CRM</p>' if len(unt) > 40 else ""))
    else:
        body += section(h("🚨 New leads with no call / note", GREEN) + alert(f"<b>Every new lead from yesterday on {_names(d)} already has a call or a note.</b>", "green"))

    # suggestion: who should get the best leads
    srows = []
    for br, name in BR_ORDER:
        for i, p in enumerate((d.get("suggest") or {}).get(br, []), 1):
            q = round(100 * p["noted"] / p["calls"]) if p["calls"] else 0
            srows.append([f'<b style="color:{GREEN};">{"⭐" if i == 1 else i}</b>',
                          f'<b style="white-space:nowrap;">{E(p["name"])}</b><div style="font-size:11px;color:{GREY};white-space:nowrap;">{E(p["role"])} · {E(name)}</div>',
                          f'{p["calls"]} calls · <b>{p["noted"]}</b> with a proper note ({q}%)<div style="font-size:11px;color:{GREY};margin-top:2px;">'
                          f'{p["ret_m"]} retained this month · ROI {p["roi"]:g}%</div>'])
    if not srows:
        body += section(h("⭐ Suggested for the best leads", AMBER) +
                        alert("<b>Nobody qualified yesterday</b> – no team member made 5+ calls with a proper note on at least half of them.", "red"))
    if srows:
        body += section(h("⭐ Suggested for the best leads", GREEN) +
                        alert("<b>These team members are working well and write proper call notes.</b> Please give them the best (hot) leads first.", "green") +
                        '<div style="height:10px;"></div>' + _table(["", "Team member", "Why"], srows, ["center", "left", "left"]) +
                        f'<p style="margin:8px 0 0;font-size:11.5px;color:{GREY};">Top 3 per branch. Score = 40% call-note quality yesterday (a note of 20+ characters '
                        f'on the call or on the same lead, same day) + 40% ROI this month + 20% calls made yesterday. Not suggested: fewer than 5 calls yesterday, under half of them with a proper note, or a current warning.</p>')

    # 2. branch tables
    for br, name in BR_ORDER:
        P = sorted([p for p in d["per"] if p["branch"] == br], key=lambda p: p["rank"])
        if not P:
            continue
        best = P[0]["id"]
        rows = [[f'<b style="color:{DEEP};">{p["rank"]}</b>',
                 f'<b style="white-space:nowrap;">{E(p["name"])}</b><div style="font-size:11px;color:{GREY};white-space:nowrap;">{E(p["role"])}</div>',
                 str(p["created_y"]), f'<span style="color:{RED if p["cold_y"] else GREY};font-weight:700;">{p["cold_y"]}</span>',
                 str(p["owned_m"]), str(p["created_m"]), f'<b style="color:{GREEN if p["ret_m"] else GREY};">{p["ret_m"]}</b>',
                 _roi(p["roi"], p["id"] == best)] for p in P]
        body += section(h(f"🏢 {E(name)} branch – {len(P)} team member{'s' if len(P) != 1 else ''}") +
                        _table(["#", "Name · role", "Created<br>yesterday", "Cold<br>yesterday", f"Leads owned<br>({E(d['month_label'][:3])})",
                                f"Created<br>({E(d['month_label'][:3])})", f"Retained<br>({E(d['month_label'][:3])})", "ROI"],
                               rows, ["center", "left", "center", "center", "center", "center", "center", "center"], scroll=True))
    body += section(f'<p style="margin:0;font-size:11.5px;color:{GREY};">ROI = retained (paid) this month ÷ leads the person created this month '
                    f'(cold leads included) × 100. Rank inside each branch: ROI first, then retained, then leads created. '
                    f'Leads owned = leads created this month that the person owns now. On a phone, swipe the tables sideways.</p>', "4px 28px 6px")

    # 3. cold leads yesterday
    C = d["cold"]
    if C:
        by = {}
        for c in C:
            by[c["by"] or "–"] = by.get(c["by"] or "–", 0) + 1
        chips = " ".join(f'<span style="display:inline-block;margin:2px 4px 2px 0;background:#FDF2F2;border:1px solid #F3C2C8;color:{RED};'
                         f'font-size:11.5px;font-weight:700;padding:3px 9px;border-radius:999px;">{E(k)}: {v}</span>'
                         for k, v in sorted(by.items(), key=lambda kv: -kv[1]))
        r3 = [[f'<div style="font-size:11px;color:{RED};font-weight:800;">❄️ {E(c["by"] or "–")} · {c["at"].strftime("%I:%M %p").lstrip("0")} · {E(c["office"])}</div>'
               f'<b>{E(c["lead"])}</b><div style="font-size:11.5px;margin-top:2px;">{_tel(c["phone"])}</div>',
               (f'<span style="font-size:12px;color:#374151;">{E(c["note"])}</span>' if c["note"] else f'<span style="color:{RED};font-size:12px;font-weight:700;">No note</span>'),
               _open(c["id"])] for c in C[:60]]
        body += section(h(f"❄️ Leads marked COLD yesterday ({len(C)})", RED) +
                        f'<div style="margin:0 0 10px;">{chips}</div>' +
                        _table(["Made cold by · lead · phone", "Last note", ""], r3) +
                        (f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};">+ {len(C) - 60} more in Zoho CRM</p>' if len(C) > 60 else "") +
                        f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};">Cold leads move to Reema Rawalia by workflow – turn them hot again and give them back to the team.</p>')
    else:
        body += section(h("❄️ Leads marked COLD yesterday", GREEN) + alert("<b>No lead was marked cold yesterday.</b>", "green"))

    body += section('<p style="margin:0;font-size:13px;color:#374151;">Every number comes from Zoho CRM for this day. Reply to this email if anything looks wrong.</p>'
                    + SIGN, "6px 28px 4px")
    return _fit(shell("Daily Sales Team Lead Report", f"Marketing Team · {E(d['date_label'])}", body))
