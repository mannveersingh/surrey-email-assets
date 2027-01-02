"""Emails for the FILING HEAD (Charnjeet Kaur "Charan", charan@surreyic.ca) – added 14 Dec 2026, Mannveer.

1. 10:00 AM IST (sent at the end of `run.py filing`, after the officer emails), CC the Ludhiana branch manager:
   team result for the report day (collected vs daily target, target-period progress, 24-hour stage misses, check-in /
   check-out), who needs extra effort, warnings (misses not cleared after the 4 PM reminder), the deals from Ludhiana and
   Karnal that are RETAINED but still have NO caseworker (stage before "Caseworker Assigned"), and team issues + solutions.
2. 5:15 PM IST (`run.py filingevening`): the day's summary in the exact WhatsApp format Charan sends to the boss
   (copy–paste ready), plus the deal list behind every number.

Rules (same as the officer emails, see filing.py): collected = confirmed Second Payment (₹) by deal Owner on its
confirmation date, Hold deals never counted. Files submitted = deals of the team whose Stage was changed to
"File Submitted." on the day (read from each deal's Zoho history). Everything is read-only.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import data as D
from filing import inr, collections, amount, phone, INR
from email_engine import (E, CRM_BASE, RED, DEEP, GREY, LINE, SOFT, GREEN, AMBER, GRAD, FONT,
                          shell, kpis, h, section, alert, numbered)
from filing_engine import _k, _url, _open, _phone, _stage, _deal_table, _deal_cell, SIGN, DARK_LINK, _fit

PRE_CASEWORKER = ["Qualification", "Initial Contact", "Signed Agreement", "Initial Pay", "Needs Analysis",
                  "Signed Agreement & Payment Received", "Value Proposition"]
ORDER = ["1126240000010862065", "1126240000002033001", "1126240000002033005", "1126240000002033009",
         "1126240000001780001", "1126240000015564076"]      # Lovepreet, Charu, Nisha, Priya, Bavneet, Vaishali (boss order)


def _first(u):
    return (u.get("first_name") or u.get("full_name") or "").split()[0].capitalize()


def _order(data):
    return sorted(data.values(), key=lambda d: ORDER.index(d["user"]["id"]) if d["user"]["id"] in ORDER else 99)


# ------------------------------------------------------------------ data
def unassigned(z, cfg, tz):
    """Ludhiana / Karnal deals with Retained = Yes that are still before 'Caseworker Assigned'."""
    st = ",".join(f"'{s}'" for s in PRE_CASEWORKER)
    rows = z.coql("select Deal_Name, Stage, Owner, Office_Location, Retained_Date, Group_Code, Contact_Name.Phone, Contact_Name.Mobile "
                  f"from Deals where ((Office_Location in ('Ludhiana','Karnal') and Retained = 'Yes') and Stage in ({st}))")
    names = {u["id"]: (u.get("full_name") or "").strip(" .") for u in z.users()}
    today = datetime.now(ZoneInfo(tz)).date()
    out = []
    for x in rows:
        if x.get("Office_Location") not in ("Ludhiana", "Karnal"):     # Canada deals never listed (Mannveer 14 Dec)
            continue
        rd = x.get("Retained_Date")
        days = (today - datetime.strptime(rd, "%Y-%m-%d").date()).days if rd else None
        out.append({"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or "–",
                    "phone": phone(x), "stage": x.get("Stage"), "office": x.get("Office_Location"),
                    "owner": names.get((x.get("Owner") or {}).get("id"), "–"), "retained": rd, "days": days})
    out.sort(key=lambda r: -(r["days"] or 0))
    return out


def files_submitted(z, ids, a, b):
    """{owner_id: [deal,...]} – deals whose Stage changed to 'File Submitted.' between a and b (Zoho history)."""
    own = ",".join(f"'{i}'" for i in ids)
    cand = z.coql("select Deal_Name, Owner, Group_Code, Stage from Deals where "
                  f"(Owner in ({own}) and Modified_Time between '{D.iso(a)}' and '{D.iso(b)}')")
    out = {}
    for x in cand:
        try:
            hist = z.timeline("Deals", x["id"], pages=2)
        except Exception as e:
            print("History skipped for one deal:", type(e).__name__); continue
        for ev in hist:
            t = D.P(ev.get("audited_time"))
            if not t or not (a <= t <= b):
                continue
            if any(fh.get("api_name") == "Stage" and (fh.get("_value") or {}).get("new") == "File Submitted."
                   for fh in ev.get("field_history") or []):
                out.setdefault((x.get("Owner") or {}).get("id"), []).append(
                    {"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or (x.get("Deal_Name") or "").split(" ")[0]})
                break
    return out


# ------------------------------------------------------------------ 10 AM head email
def head_email(cfg, data, un, warn):
    nm = cfg["filing"].get("head_name") or "Charan"
    D_ = _order(data)
    any_d = D_[0]
    tg = sum(d["daily_target"] for d in D_)
    got = sum(d["collected"] for d in D_)
    met = [d for d in D_ if d["met"]]
    misses = sum(len(d["misses"]) for d in D_)
    no_att = [d for d in D_ if not (d.get("attendance") or {}).get("first_in") or not (d.get("attendance") or {}).get("last_out")]
    per = any_d.get("period")
    ptg = sum(d["monthly_target"] for d in D_)
    pgot = sum(d["mtd"] for d in D_)

    body = kpis([(_k(got), "Team collected", GREEN if got >= tg else RED), (_k(tg), "Team daily target", DEEP),
                 (f"{len(met)}/{len(D_)}", "Met daily target", GREEN if len(met) == len(D_) else RED),
                 (str(misses), "24 h stage misses", RED if misses else GREEN),
                 (str(len(un)), "Retained, no caseworker", RED if un else GREEN)])
    intro = (f'Here is the filing team report for <b>{E(any_d["date_label"])}</b>. The team collected <b>{inr(got)}</b> against a '
             f'combined daily target of <b>{inr(tg)}</b>' + (f' ({inr(tg - got)} short)' if got < tg else ' – target achieved') + '. '
             + (f'For the target period {E(per["label"])} the team is at <b>{inr(pgot)}</b> of <b>{inr(ptg)}</b> '
                f'({round(100 * pgot / ptg) if ptg else 0}%) with {any_d["days_left"]} working days left.' if per else ''))
    body += section(f'<p style="margin:0 0 12px;">Dear <b>{E(nm)}</b>,</p><p style="margin:0;">{intro}</p>')

    # team scoreboard (2 columns: fits a phone)
    def who(d):
        a = d.get("attendance") or {}
        att = (f'<span style="color:{GREEN};">✓ {E(a.get("first_in"))} – {E(a.get("last_out"))}</span>' if a.get("first_in") and a.get("last_out")
               else f'<b style="color:{RED};">✗ {"No check-in" if not a.get("first_in") else "No check-out"}</b>')
        return (f'<b>{E(d["user"]["full_name"])}</b><div style="font-size:11.5px;margin-top:3px;">🕘 {att}</div>')

    def nums(d):
        col = GREEN if d["met"] else RED
        p = d.get("period")
        line2 = (f'<div style="font-size:11.5px;color:{GREY};margin-top:3px;">Period: <b style="color:{DEEP};">{_k(d["mtd"])}</b> / {_k(d["monthly_target"])} '
                 f'({round(100 * d["mtd"] / d["monthly_target"]) if d["monthly_target"] else 0}%)</div>' if p else "")
        ms = len(d["misses"])
        return (f'<b style="color:{col};white-space:nowrap;">{inr(d["collected"])} {"✓" if d["met"] else "✗"}</b>'
                f'<span style="font-size:11.5px;color:{GREY};"> / {_k(d["daily_target"])}</span>' + line2 +
                f'<div style="font-size:11.5px;margin-top:3px;color:{RED if ms else GREEN};font-weight:700;">'
                f'{"🚨 " + str(ms) + " stage miss" + ("es" if ms != 1 else "") if ms else "✓ No stage miss"}</div>')
    rows = [dict(d, id=d["user"]["id"]) for d in D_]
    body += section(h("👥 Team result – officer by officer") +
                    _deal_table(rows, [("Officer · attendance", who), ("Collected · target · misses", nums)]))

    # warnings (misses still open after the 4 PM reminder)
    if warn:
        lis = "".join(f'<li style="margin:4px 0;"><b>{E(n)}</b> – {c} deal{"s" if c != 1 else ""} still not moved after the 4 PM reminder</li>' for n, c in warn)
        body += section(h("⚠️ Warnings – not cleared after the 4 PM reminder", RED) +
                        alert(f'<ul style="margin:0;padding-left:18px;">{lis}</ul><div style="margin-top:6px;">These officers were reminded at 4 PM '
                              f'and the deals were still not moved. Please speak to them today.</div>'))

    # extra effort
    effort = []
    for d in D_:
        why = []
        if not d["met"]:
            why.append(f"{inr(d['shortfall'])} short of the daily target")
        if d["misses"]:
            why.append(f"{len(d['misses'])} deal{'s' if len(d['misses']) != 1 else ''} past the 24-hour stage limit")
        if d in no_att:
            why.append("check-in / check-out missing")
        if d.get("period") and d["per_day_needed"] > d["daily_target"]:
            why.append(f"needs {inr(d['per_day_needed'])} a day now to finish the period")
        if why:
            plan = d["plan"]
            fix = (f"Call {', '.join(E(p['deal']) for p in plan[:3])}" + (f" (+{len(plan) - 3} more)" if len(plan) > 3 else "")
                   + f" – {inr(d['plan_total'])} due." if plan else "No client with a balance due – move active files forward.")
            effort.append(f'<b>{E(d["user"]["full_name"])}</b>: {"; ".join(why)}.<div style="font-size:12px;color:{GREY};margin-top:2px;">➜ {fix}</div>')
    if effort:
        body += section(h("💪 Who needs extra effort today", RED) + numbered(effort))
    else:
        body += section(h("💪 Extra effort", GREEN) + alert("<b>Every officer met the daily target with no stage miss. Excellent.</b>", "green"))

    # retained, no caseworker
    if un:
        cols = [("Client", lambda r: _deal_cell(r) + f'<div style="font-size:12px;margin-top:3px;">{_phone(r.get("phone"))}</div>'
                 f'<div style="margin-top:4px;">{_stage(r.get("stage"))}</div>'),
                ("Office · counselor", lambda r: f'<b>{E(r["office"])}</b><div style="font-size:11.5px;color:{GREY};margin-top:2px;">{E(r["owner"])}</div>'
                 + (f'<div style="font-size:11.5px;color:{RED};font-weight:700;margin-top:2px;">retained {r["days"]} day{"s" if r["days"] != 1 else ""} ago</div>' if r["days"] is not None else "")),
                ("", lambda r: _open(r["id"], "Assign →"))]
        body += section(h(f"🧾 Retained clients with NO caseworker – please assign ({len(un)})", RED) +
                        alert(f'<b>Please assign a caseworker to each of these clients today.</b> They are retained (Retained = Yes) in '
                              f'Ludhiana / Karnal but still at a stage before <b>Caseworker Assigned</b>. Once assigned, the 24-hour rule starts for the caseworker.')
                        + '<div style="height:10px;"></div>' + _deal_table(un[:30], cols, max(0, len(un) - 30)))
    else:
        body += section(h("🧾 Caseworker assignment", GREEN) + alert("<b>Every retained Ludhiana / Karnal client has a caseworker.</b>", "green"))

    # issues and solutions
    issues = []
    if got < tg:
        due = sum(d["pipeline_due"] for d in D_)
        issues.append((f"Team collected {inr(got)} – {inr(tg - got)} below the combined daily target.",
                       f"Open balances (NOC balance) on Second Payment Request / Application in process deals total {inr(due)}. "
                       "Each officer's email lists the exact clients to call; check at 1 PM that the calls are made."))
    if per and ptg and pgot < ptg and any_d["days_left"]:
        need = (ptg - pgot) / any_d["days_left"]
        issues.append((f"Target period {per['label']}: {inr(ptg - pgot)} still pending.",
                       f"The team now needs about {inr(need)} a working day ({inr(need / max(1, len(D_)))} per officer)."))
    if misses:
        issues.append((f"{misses} assigned deal{'s' if misses != 1 else ''} still before Document Request after 24 hours.",
                       "Ask each caseworker to call the client today and move the stage – the list is in their email."))
    if no_att:
        issues.append((f"{len(no_att)} officer{'s' if len(no_att) != 1 else ''} without complete check-in / check-out: "
                       + ", ".join(E(d['user']['full_name']) for d in no_att) + ".",
                       "Check-in and check-out are compulsory. Ask them to regularize in Zoho People today."))
    gaps = sum(len(d["gaps"]) for d in D_)
    if gaps:
        issues.append((f"{gaps} open deal{'s' if gaps != 1 else ''} with empty key fields (NOC balance, group code, currency or phone).",
                       "Ask the officers to fill every field – the collection plan and these reports are built only from CRM."))
    if un:
        issues.append((f"{len(un)} retained client{'s' if len(un) != 1 else ''} waiting for a caseworker.",
                       "Assign them today so documents can start – every day waiting delays the second payment."))
    if issues:
        it = "".join(f'<tr><td style="padding:10px 12px;border-bottom:1px solid {LINE};{FONT}font-size:13px;line-height:1.55;">'
                     f'<b style="color:{RED};">Issue:</b> {i}<div style="margin-top:4px;"><b style="color:{GREEN};">Solution:</b> {s}</div></td></tr>'
                     for i, s in issues)
        body += section(h("🛠 Filing department – issues and solutions") +
                        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-radius:8px;border-collapse:separate;">{it}</table>')
    body += section('<p style="margin:0;font-size:13px;color:#374151;">Every number comes from Zoho CRM and Zoho People for this day. '
                    'If something looks wrong, reply to this email.</p>' + SIGN, "6px 28px 4px")
    return _fit(shell("Filing Head Daily Report", f'{E(nm)} – Filing Head, India · {E(any_d["date_label"])}', body))


# ------------------------------------------------------------------ 5:15 PM evening summary
def evening_text(rows, total, nfiles):
    """Exactly the WhatsApp format Charan sends to the boss."""
    lines = ["Good Evening, Sir", "", f"Today Received Payment - {inr(total).replace('₹', '')}", f"Total Submitted File - {nfiles}", ""]
    for r in rows:
        lines.append(f"{r['name']} Payment – {int(round(r['amount']))}")
        lines.append(f"File – {', '.join(f['group'] for f in r['files']) if r['files'] else '00'}")
        lines.append("")
    return "\n".join(lines).rstrip()


def evening_email(day_label, rows, total, nfiles, other, nm="Charnjeet Kaur"):
    txt = evening_text(rows, total, nfiles)
    block = "<br>".join(E(l) if l else "&nbsp;" for l in txt.split("\n"))
    body = kpis([(_k(total), "Received today", GREEN if total else GREY), (str(nfiles), "Files submitted", DEEP),
                 (str(sum(1 for r in rows if r["amount"])), "Officers with payment", DEEP)])
    body += section(f'<p style="margin:0 0 10px;">Dear <b>{E(nm)}</b>,</p>'
                    f'<p style="margin:0 0 12px;">Here is today\'s filing summary (<b>{E(day_label)}</b>), ready for WhatsApp. '
                    f'Press and hold (phone) or select (computer) the text in the box, copy it and paste it in WhatsApp.</p>'
                    f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:2px dashed {DEEP};border-radius:10px;background:#FFFDF7;">'
                    f'<tr><td style="padding:14px 16px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.55;color:#111;">{block}</td></tr></table>')
    # details behind the numbers
    det = ""
    for r in rows:
        pays = "".join(f'<div style="font-size:12.5px;margin-top:3px;">💰 <a href="{E(_url(p["id"]))}" style="color:{DARK_LINK};text-decoration:none;">'
                       f'{E(p["group"])} · {E(p["deal"])}</a> – <b style="color:{GREEN};">{inr(p["amount"])}</b></div>' for p in r["payments"])
        fl = "".join(f'<div style="font-size:12.5px;margin-top:3px;">📁 <a href="{E(_url(f["id"]))}" style="color:{DARK_LINK};text-decoration:none;">'
                     f'{E(f["group"])} · {E(f["deal"])}</a> – File Submitted</div>' for f in r["files"])
        det += (f'<tr><td style="padding:10px 12px;border-bottom:1px solid {LINE};{FONT}font-size:13px;">'
                f'<b>{E(r["full"])}</b> – <b style="color:{GREEN if r["amount"] else GREY};">{inr(r["amount"])}</b> · {len(r["files"])} file{"s" if len(r["files"]) != 1 else ""}'
                + (pays or f'<div style="font-size:12.5px;color:{GREY};margin-top:3px;">No confirmed second payment today</div>') + fl + '</td></tr>')
    body += section(h("🔎 Details – deals behind each number") +
                    f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-radius:8px;border-collapse:separate;">{det}</table>'
                    + (f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};">Also confirmed today in another currency (not added): {E(other)}</p>' if other else "")
                    + f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};">Payment = Second Payment Confirmation “Yes” with today\'s confirmation date '
                    f'(Hold deals not counted). File = stage changed to “File Submitted.” today.</p>')
    body += section(SIGN, "6px 28px 4px")
    return _fit(shell("Filing Evening Summary", f"{E(nm)} – Filing Head, India · {E(day_label)}", body))


def run_evening(args, cfg, z, send, label):
    from filing import team
    tz = cfg["offices"]["india"]["tz"]
    now = datetime.now(ZoneInfo(tz))
    day = args.day or now.date().isoformat()
    if (now.weekday() == 6 or day in cfg["offices"]["india"].get("holidays", [])) and not (args.day or args.force):
        print("Sunday / India holiday – no evening summary"); return
    users = team(cfg, z)
    ids = [u["id"] for u in users]
    a, b = D.day_window(tz, day)
    b = min(b, now) if not args.day else b
    skip = set(cfg["filing"].get("never_count_stages") or [])
    pays = [x for x in collections(z, ids, day, day) if x.get("Stage") not in skip]
    files = files_submitted(z, ids, a, b)
    rows, other = [], []
    for u in sorted(users, key=lambda u: ORDER.index(u["id"]) if u["id"] in ORDER else 99):
        mine = [x for x in pays if (x.get("Owner") or {}).get("id") == u["id"]]
        inr_ = [x for x in mine if x.get("Payment_Currency") in INR]
        other += [f'{x.get("Group_Code") or x.get("Deal_Name")} {round(amount(x))} {x.get("Payment_Currency")}' for x in mine if x.get("Payment_Currency") not in INR]
        rows.append({"name": _first(u), "full": u["full_name"], "amount": sum(amount(x) for x in inr_),
                     "payments": [{"deal": x.get("Deal_Name") or "Deal", "id": x["id"], "group": x.get("Group_Code") or "–", "amount": amount(x)} for x in inr_],
                     "files": files.get(u["id"], [])})
    total = sum(r["amount"] for r in rows)
    nfiles = sum(len(r["files"]) for r in rows)
    html = evening_email(label(day), rows, total, nfiles, ", ".join(other), cfg["filing"].get("head_name") or "Charan")
    live = bool(cfg["filing"].get("live"))
    saved = cfg["test_mode"]
    cfg["test_mode"] = saved or not live
    try:
        res = send(z, cfg, f"filingevening:{day}:head", cfg["filing"]["head"], f"Filing Evening Summary – {label(day)}", html,
                   cfg["filing"].get("evening_cc") or None, args, tz, cfg["filing"].get("head_name") or "Charan")
    finally:
        cfg["test_mode"] = saved
    print(f"Filing evening summary: {res}")
