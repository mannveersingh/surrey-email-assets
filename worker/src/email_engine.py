import re
"""Surrey Immigration – daily CRM email engine.
Usage:
  python3 email_engine.py staff  data.json  out_dir/   -> one HTML per staff member (out_dir/<user_id>.html)
  python3 email_engine.py boss   data.json  out.html
data.json schemas are documented in the runbook (STAFF_SCHEMA / BOSS_SCHEMA).
Design: Surrey red theme, white header with logo, red gradient banner/footer,
responsive (desktop 5 cards per row, tablet 3, phone 2)."""
import json, sys, os, html

LOGO = "https://raw.githubusercontent.com/mannveersingh/surrey-email-assets/main/surrey-logo-300.png"
CRM_BASE = "https://crm.zoho.in/crm/org60059564997/tab/"
RED, DARK, GREY, LINE, SOFT = "#C8102E", "#2B2B2B", "#5F6670", "#EBD3D5", "#FBF6F6"
DEEP, PINK = "#8A0F17", "#FDF1F1"
GREEN, AMBER = "#15803D", "#B45309"
GRAD = f"background-color:{DEEP};background-image:linear-gradient(120deg,#7A0C14 0%,{DEEP} 35%,#B3121F 70%,{RED} 100%);"
FONT = "font-family:Inter,'Segoe UI',Arial,sans-serif;"   # short: it is repeated ~60 times (email size limit)
E = lambda t: html.escape(str(t)) if t is not None else ""

# PHONES: SAME LAYOUT AS DESKTOP (Mannveer, 10 Dec 2026) – nothing is stacked or hidden, only text and spacing
# get smaller so the whole desktop design fits the screen and the email stays short.
CSS = """<style>
.kpi{box-sizing:border-box}
.mshow{display:none}
@media only screen and (min-width:641px){.kpi .d1{min-height:1.3em!important} .kpi .d2{min-height:2.6em!important} .kpi .d3{min-height:3.9em!important} .kpi .d4{min-height:5.2em!important}}
@media only screen and (max-width:640px){
 .wrap{padding:0!important}
 .card{border-radius:0!important;border-left:0!important;border-right:0!important}
 .px{padding-left:10px!important;padding-right:10px!important;font-size:12.5px!important}
 .logo{width:62px!important}
 .hdr-l{width:68px!important}
 .hdr-r{font-size:10.5px!important}
 .h1{font-size:17px!important}
 .kpi{padding:8px 1px 7px!important;border-radius:7px!important}
 .kpi .n{font-size:16px!important}
 .kpi .kl{font-size:8.5px!important;margin-top:3px!important}
 .kpi.k3{min-width:30%!important} .kpi.k4{min-width:22.4%!important}
 .kpi .m1{min-height:1.3em!important} .kpi .m2{min-height:2.6em!important} .kpi .m3{min-height:3.9em!important} .kpi .m4{min-height:5.2em!important}
 .half,.third{padding:10px 8px!important}
 .tbl td{padding:6px 3px!important;font-size:10.5px!important}
 .tbl span{font-size:8.5px!important;padding:2px 4px!important;white-space:normal!important;line-height:1.3!important;border-radius:8px!important}
 .tbs td{padding:6px 2px!important;font-size:10px!important}
 .tl td{font-size:8px!important}
 .al{padding:10px 8px!important}
 .lad{padding:8px 2px!important}
 .lad .lb{font-size:10px!important}
 .lad .st{font-size:8px!important}
 .tbw td{padding:5px 2px!important;font-size:9px!important}
 .tbw span{font-size:7.5px!important;padding:2px 3px!important}
 .tbw .nw{white-space:normal!important;font-size:9px!important;padding:0!important}
 .medal{width:64px!important;height:64px!important;line-height:64px!important;font-size:32px!important}
 .rib{font-size:10px!important;letter-spacing:.5px!important;padding:5px 10px!important}
 .big{font-size:30px!important}
 .stt{padding:7px 1px!important}
 .stt .sn{font-size:15px!important}
 .stt .sl{font-size:8.5px!important}
 .trk div{font-size:8px!important}
 .trk{padding:4px 0!important}
 .hdc{font-size:8.5px!important;letter-spacing:.4px!important}
 .bic{width:44px!important;height:44px!important;line-height:44px!important;font-size:21px!important}
 .band{padding:8px 6px 9px!important}
 .chip{font-size:9px!important;padding:3px 7px!important;margin:2px 1px!important}
 .mot{font-size:11.5px!important}
}
</style>"""

def _hdr(t):
    """Header row: logo + desk name. Layout changes with the weekly theme (themes.py)."""
    lay = (t or {}).get("header", "classic")
    if lay == "centered":
        return f"""<tr><td class="px" align="center" style="padding:16px 28px 12px;background:#fff;">
 <img class="logo" src="{LOGO}" alt="Surrey Immigration Consultancy" width="92" style="display:block;margin:0 auto;width:92px;height:auto;border:0;">
 <div class="hdc" style="{FONT}font-size:10.5px;letter-spacing:1.6px;text-transform:uppercase;color:{GREY};margin-top:8px;"><b style="color:{DEEP};">Surrey Immigration Consultancy</b> &nbsp;·&nbsp; CRM Performance Desk</div>
</td></tr>"""
    right = f'<b style="color:{DEEP};font-size:13px;">Surrey Immigration Consultancy</b><br>CRM Performance Desk'
    if lay == "badge":
        right = (f'<b style="color:{DEEP};font-size:13px;">Surrey Immigration Consultancy</b><br>'
                 f'<span style="display:inline-block;margin-top:4px;background:{DEEP};color:#fff;font-size:9.5px;font-weight:700;letter-spacing:1px;'
                 f'padding:3px 9px;border-radius:999px;text-transform:uppercase;">CRM Performance Desk</span>')
    return f"""<tr><td class="px" style="padding:16px 28px;background:#fff;">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
  <td width="110" class="hdr-l" valign="middle"><img class="logo" src="{LOGO}" alt="Surrey Immigration Consultancy" width="100" style="display:block;width:100px;height:auto;border:0;"></td>
  <td align="right" valign="middle" class="hdr-r" style="{FONT}font-size:12px;color:{GREY};line-height:1.6;">{right}</td>
 </tr></table></td></tr>"""


HABITS = ["📞 Same-day first calls", "📝 A clear note after every call", "⏰ Follow-ups on time",
          "💳 Payments confirmed", "🤝 Listen, then guide", "📅 Meetings booked", "🎯 Retain every good lead"]


def _strip(cols, hgt=5):
    cells = "".join(f'<td style="background:{c};height:{hgt}px;line-height:{hgt}px;font-size:0;">&nbsp;</td>' for c in cols)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;"><tr>{cells}</tr></table>'


def _band(t, compact=False):
    """The graphic band under the banner: colour strip (changes daily), day + work-habit chips, this week's motto.
    compact (very long emails, Zoho size limit): motto + strip only."""
    chip = lambda x: (f'<span class="chip" style="display:inline-block;margin:3px;background:#fff;border:1px solid {LINE};color:{DEEP};'
                      f'font:700 10.5px Arial,sans-serif;padding:4px 10px;border-radius:99px;white-space:nowrap;">{x}</span>')
    # Mannveer, 11 Dec 2026: never say the email is automated – chips are the day + work habits (change daily)
    k = t.get("day_index", 0)
    habits = [HABITS[(k + i) % len(HABITS)] for i in (0, 3)]
    chips = chip(f'🗓️ {E(t["weekday"])}') + "".join(chip(x) for x in habits)
    if t.get("focus"):
        chips += chip(f'🎯 {E(t["focus"])}')
    if compact:
        chips = ""
    motto = (f'<div class="mot" style="{FONT}font-size:13px;font-style:italic;color:{DEEP};margin-top:6px;line-height:1.5;">'
             f'💡 “{E(t["motto"])}”</div>')
    if t.get("band") == "chips":
        inner = f'<div style="font-size:0;">{chips}</div>{motto}'
        return (f'<tr><td class="px band" align="center" style="background:{t["band_bg"]};padding:12px 22px 12px;border-bottom:1px solid {LINE};">{inner}</td></tr>'
                f'<tr><td style="padding:0;">{_strip(t["strip"], 3)}</td></tr>')
    return (f'<tr><td style="padding:0;">{_strip(t["strip"], 5)}</td></tr>'
            f'<tr><td class="px band" align="center" style="background:{t["band_bg"]};padding:10px 22px 12px;border-bottom:1px solid {LINE};">'
            f'{motto}<div style="font-size:0;margin-top:6px;">{chips}</div></td></tr>')


_TBL = re.compile(r'(<table\b[^>]*class="tbl[^"]*"[^>]*>.*?</table>)', re.S)


def phone_safe(html):
    """Wide data tables scroll sideways inside the email instead of making the whole email wider than a phone.
    Works without @media (Zoho Mail drops it). width:0 + min-width:100% keeps the desktop look pixel-identical
    (checked 14 Dec 2026 on boss, branch and staff previews)."""
    if 'data-ps="1"' in html:
        return html
    return _TBL.sub(lambda m: '<div data-ps="1" style="overflow-x:auto;-webkit-overflow-scrolling:touch;width:0;min-width:100%;">'
                    + m.group(1) + '</div>', html)


def shell(title, subtitle, body, width=640):
    try:
        import themes as TH            # weekly look (repo worker/src/themes.py); without it = classic look
        t = TH.CURRENT
    except ImportError:
        TH, t = None, None
    if t:
        icon = TH.icon_for(title)
        banner = f"""<tr><td class="px" style="{GRAD}padding:20px 28px;{FONT}color:#fff;">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td valign="middle" style="{FONT}color:#fff;">
  <div style="font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#FFD6D8;font-weight:700;">{E(title)}</div>
  <div class="h1" style="font-size:22px;font-weight:800;margin-top:6px;line-height:1.3;color:#fff;">{subtitle}</div></td>
  <td width="72" align="right" valign="middle"><div class="bic" style="width:62px;height:62px;line-height:62px;border-radius:50%;text-align:center;font-size:30px;background:rgba(255,255,255,.14);border:2px solid rgba(255,255,255,.38);">{icon}</div></td>
 </tr></table></td></tr>{'' if title == 'Notice of Termination' else _band(t, len(body) > 47000)}"""
        foot = ""
    else:
        banner = f"""<tr><td class="px" style="{GRAD}padding:22px 28px;{FONT}color:#fff;">
  <div style="font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#FFD6D8;font-weight:700;">{E(title)}</div>
  <div class="h1" style="font-size:22px;font-weight:800;margin-top:6px;line-height:1.3;color:#fff;">{subtitle}</div>
</td></tr>"""
        foot = ""
    out = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title>{CSS}</head>
<body style="margin:0;padding:0;background:#F4EEEE;{FONT}color:{DARK};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="wrap" style="background:#F4EEEE;padding:28px 12px;"><tr><td align="center">
<table role="presentation" width="{width}" cellpadding="0" cellspacing="0" class="card" style="max-width:{width}px;width:100%;background:#fff;border-radius:14px;overflow:hidden;border:1px solid #E7D2D3;">
{_hdr(t)}
{banner}
{body}
<tr><td class="px" style="{GRAD}padding:20px 28px;{FONT}color:#FFE3E4;font-size:11px;line-height:1.8;" align="center">
 <b style="color:#fff;font-size:12px;">Surrey Immigration Consultancy</b><br>Surrey, BC &nbsp;·&nbsp; Ludhiana &nbsp;·&nbsp; Karnal{foot}
</td></tr></table></td></tr></table></body></html>"""
    out = phone_safe(out)
    return TH.recolor(out, t) if t else out

_NARROW, _WIDE = set("iljtfrI.,:;'|!() /·-"), set("mwMW%@")

def _label_lines(text, px=76, size=11):
    """How many lines a label needs in the narrowest KPI box (86 px wide, phone without @media). Rough Arial widths, tuned 16 Dec 2026 on every preview label (never too low)."""
    lines, cur = 1, 0.0
    for word in str(text).split():
        w = sum(size * (0.3 if ch in _NARROW else 0.85 if ch in _WIDE else 0.66 if ch.isupper() else 0.56) for ch in word)
        add = w if cur == 0 else cur + size * 0.28 + w
        if add > px and cur:
            lines, cur = lines + 1, w
        else:
            cur = add
    return lines

def kpis(items, rows2=None):
    """KPI boxes (Mannveer 16 Dec 2026: no uneven boxes, no box alone on a line).
    - all boxes of one email have the SAME height: one number size for the set, the label area reserves the lines of the
      longest label (em, so the @media shrink keeps it equal), and flex stretches each row where the mail app supports it;
    - rows2 is NOT a separate block any more: both lists flow as ONE set, so 5 + 5 staff boxes are 5+5 on desktop and
      4+4+2 on phones (was 4+1+4+1);
    - the box width / min-width is picked from the number of boxes so rows split evenly without @media (Zoho drops it):
      3 boxes = one row · 5 = one row on desktop, 3+2 on phones · 10 = 5+5 desktop, 4+4+2 phones."""
    allset = list(items) + list(rows2 or [])
    return f'<tr><td class="px" style="background:#fff;padding:20px 22px 10px;text-align:center;font-size:0;border-bottom:1px solid {LINE};">{_kpi_row(allset)}</td></tr>'

def _kpi_layout(n):
    """(width %, min-width px, class) so n boxes wrap evenly. Desktop: at most 5 a row; phones: at most 4 a row.
    Measured 16 Dec 2026: the box area is 290–360 px on 360–430 px phones without @media (Zoho) and 340–410 px with it.
    min-width (px) gives the phone split without @media; class k3/k4 (@media) forces it exactly where @media works."""
    d = -(-n // -(-n // 5))                     # desktop boxes per row, balanced (6 -> 3+3, 7 -> 4+3, 9 -> 5+4)
    k = -(-n // -(-n // 4))                     # phone boxes per row, balanced (5 -> 3+2, 9 -> 3+3+3, 10 -> 4+4+2)
    width = {4: 21.0, 3: 26.0}.get(d, 18.4) if n > 5 else 18.4
    if n <= 3:
        return width, 86, ""
    return (width, 67, "k4") if k == 4 else (width, 91, "k3")   # 67: 4 fit 290 px, 5 do not fit 360 px · 91: 3 fit, 4 do not

def _kpi_row(allset):
    width, minw, cls = _kpi_layout(len(allset))
    box = max(minw, width / 100 * 290)          # narrowest box: 360 px phone, no @media
    mbox = max({"k3": 30.0, "k4": 22.4}.get(cls, 0) / 100 * 340, minw if not cls else 0, width / 100 * 340)   # with @media
    longest = max(len(str(n)) for n, _, _ in allset)
    size = 24 if longest <= 4 else (20 if longest <= 5 else (17 if longest <= 6 else 15))
    size = max(13, min(size, int((box - 14) / (longest * 0.62))))
    lines = max(_label_lines(l, px=box - 10) for _, l, _ in allset)
    small = min(4, max(_label_lines(l, px=(mbox - 4) * 11 / 8.5 - 4) for _, l, _ in allset))   # phones WITH @media: 8.5px label
    wide = min(4, max(_label_lines(l, px=width / 100 * 560 - 10) for _, l, _ in allset))   # desktop WITH <style> (box area 560–596 px)
    k = f" {cls}" if cls else ""
    cells = "".join(f"""<div class="kpi{k}" style="display:inline-block;box-sizing:border-box;vertical-align:top;width:{width}%;min-width:{minw}px;margin:0 0.8% 10px;background:#fff;border:1px solid {LINE};border-top:4px solid {c};border-radius:10px;padding:14px 6px 12px;text-align:center;{FONT}"><div class="n" style="font-size:{size}px;font-weight:800;color:{c};line-height:1.1;">{E(n)}</div><div class="kl m{small} d{wide}" style="font-size:11px;color:{GREY};margin-top:6px;line-height:1.3;min-height:{lines * 1.3:.1f}em;">{E(l)}</div></div>""" for n,l,c in allset)
    return f'<div style="text-align:center;font-size:0;">{cells}</div>'   # no flex: Zoho Mail drops flex-wrap (21 Dec 2026)

def h(text, color=DEEP):
    return f'<div style="font-size:15px;font-weight:800;color:{color};margin:0 0 12px;padding:2px 0 2px 10px;border-left:4px solid {RED};">{text}</div>'

def section(inner, pad="22px 28px 6px"):
    return f'<tr><td class="px" style="padding:{pad};{FONT}font-size:14px;line-height:1.6;">{inner}</td></tr>'

def badge(text, kind):
    bg, fg = {"ok":("#E7F7EE",GREEN),"rem":("#FFF4E5",AMBER),"w":("#FDE2E3",RED),"final":(RED,"#fff"),
              "review":(DEEP,"#fff"),"info":("#EEF0F2",GREY)}[kind]
    return f'<span style="display:inline-block;background:{bg};color:{fg};font-size:11px;font-weight:700;padding:3px 9px;border-radius:999px;letter-spacing:.5px;white-space:nowrap;">{E(text)}</span>'

def alert(inner, tone="red"):
    bd, bg = (RED, "#FDF2F2") if tone=="red" else (GREEN, "#EEFAF2")
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-left:5px solid {bd};border-radius:8px;background:{bg};"><tr><td class="al" style="padding:14px 16px;{FONT}font-size:13px;line-height:1.7;">{inner}</td></tr></table>'

def numbered(items):
    return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;line-height:1.6;">' + "".join(
        f'<tr><td width="26" valign="top" style="color:{RED};font-weight:800;">{i}</td><td style="padding-bottom:9px;">{t}</td></tr>' for i,t in enumerate(items,1)) + '</table>'

def ladder(level=None):
    steps=[("Warning 1","#FFF6E8","#F6D9A8","#9A5B00"),("Warning 2","#FFEBDD","#F5C3A0","#9A3412"),("Warning 3","#FDE4E6","#F2B8BD",RED),("Final Warning",RED,RED,"#fff"),("Mgmt Review",DEEP,DEEP,"#fff")]   # short words: 5 steps fit a 360 px phone
    cells=""
    for i,(t,bg,bd,fg) in enumerate(steps,1):
        cur = (level==i)
        ring = f"box-shadow:0 0 0 3px {DARK};" if cur else ""
        here = f'<div class="lb" style="font-size:10px;font-weight:800;color:{fg};margin-top:4px;">◀ YOU ARE HERE</div>' if cur else ""
        cells+=f'<td class="lad" width="20%" valign="middle" style="width:20%;background:{bg};border:1px solid {bd};border-radius:10px;padding:10px 2px;text-align:center;{ring}{FONT}"><div class="st" style="font-size:9.5px;font-weight:700;color:{fg};opacity:.85;letter-spacing:.5px;">STEP {i}</div><div class="lb" style="font-size:11px;font-weight:800;color:{fg};margin-top:4px;line-height:1.25;">{t}</div>{here}</td>'
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="4" style="margin-top:10px;border-collapse:separate;table-layout:fixed;"><tr>{cells}</tr></table>'

def link_table(head, rows, more=0):
    """rows: [(name, detail, url)]"""
    r = ""
    for i,(n,d,u) in enumerate(rows):
        bg = SOFT if i%2 else "#fff"
        r += f'<tr style="background:{bg};"><td style="padding:9px 10px;border-bottom:1px solid {LINE};font-weight:600;">{E(n)}<div class="mshow" style="display:none;font-size:11px;font-weight:400;color:{GREY};margin-top:2px;">{E(d)}</div></td><td class="hm" style="padding:9px 10px;border-bottom:1px solid {LINE};color:{GREY};">{E(d)}</td><td align="right" style="padding:9px 10px;border-bottom:1px solid {LINE};white-space:nowrap;"><a href="{E(u)}" style="color:{RED};font-weight:700;text-decoration:none;">Open →</a></td></tr>'
    if more: r += f'<tr><td colspan="3" style="padding:10px;color:{GREY};font-size:12px;">+ {more} more in Zoho CRM</td></tr>'
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">
<tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">{E(head[0])}</td><td class="hm" style="padding:9px 10px;font-weight:700;">{E(head[1])}</td><td style="padding:9px 10px;"></td></tr>{r}</table>'''

LEVEL_TXT = {0:"REMINDER", 1:"WARNING 1", 2:"WARNING 2", 3:"WARNING 3", 4:"FINAL WARNING", 5:"MANAGEMENT REVIEW"}


APP_COL = {"CRM":"#C8102E","Cliq":"#2563EB","Sign":"#D97706","WorkDrive":"#15803D","Mail":"#7C3AED","Forms":"#0E7490"}
def _hm(m): hh,mm=divmod(int(m),60); return f'{(hh-1)%12+1}:{mm:02d} {"AM" if hh<12 else "PM"}'
def _dur(m): m=int(m); return f'{m//60}h {m%60:02d}m' if m>=60 else f'{m}m'
def multi_app_time(t):
    """t: {tz, apps:[{name, minutes:[int minute-of-day], detail, status:'ok'|'partial'|'na', note}]}"""
    apps=[a for a in t["apps"]]
    live=[a for a in apps if a.get("minutes")]
    allm=sorted(m for a in live for m in a["minutes"])
    if not allm:
        return alert('<b style="color:'+RED+';">No activity was recorded in any Zoho app on this day.</b>')
    hours={}
    for a in live:
        for m in a["minutes"]: hours.setdefault(m//60,{}).setdefault(a["name"],0); hours[m//60][a["name"]]+=1
    lo=min(9,min(hours)); hi=max(19,max(hours))
    cells=""
    for hr in range(lo,hi+1):
        c=hours.get(hr)
        if c:
            tot=sum(c.values()); used=[a for a in live if c.get(a["name"])]
            raw={a["name"]:max(c[a["name"]]/tot,0.3) for a in used}; rs=sum(raw.values()); segs=""
            for a in used:
                segs+=f'<td width="{round(100*raw[a["name"]]/rs)}%" style="background:{APP_COL[a["name"]]};height:18px;font-size:0;line-height:0;">&nbsp;</td>'
            bar=f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;border-radius:3px;overflow:hidden;border-collapse:collapse;"><tr>{segs}</tr></table>'
        else:
            bar='<div style="height:18px;border-radius:3px;background:#EFE3E4;"></div>'
        cells+=f'<td align="center" valign="top" style="padding:0 1px;">{bar}<div style="font-size:10px;color:{GREY};margin-top:3px;">{(hr-1)%12+1}{"a" if hr<12 else "p"}</div></td>'
    legend=" &nbsp; ".join(f'<span style="white-space:nowrap;"><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:{APP_COL[a["name"]]};vertical-align:middle;"></span> {E(a["name"])}</span>' for a in apps if a.get("status")!="na")
    # per-app table
    hd=f'<tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">App</td><td align="center" style="padding:9px 6px;font-weight:700;">First</td><td align="center" style="padding:9px 6px;font-weight:700;">Last</td><td align="right" style="padding:9px 10px;font-weight:700;">Actions</td></tr>'
    rws=""
    for i,a in enumerate(apps):
        bg=SOFT if i%2 else "#fff"; dot=f'<i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:{APP_COL[a["name"]]};vertical-align:middle;margin-right:6px;"></i>'
        sub="".join(f'<div style="font-size:11px;font-weight:400;color:{GREY};margin-top:2px;line-height:1.35;">{x}</div>' for x in (a.get("detail"),a.get("note")) if x)
        if a.get("status")=="na":
            rws+=f'<tr style="background:{bg};"><td style="padding:9px 10px;border-bottom:1px solid {LINE};font-weight:600;color:{GREY};">{dot}{E(a["name"])}{sub}</td><td colspan="3" align="right" style="padding:9px 10px;border-bottom:1px solid {LINE};color:{GREY};font-size:12px;">Not tracked yet</td></tr>'
            continue
        ms=sorted(a.get("minutes") or [])
        f_,l_=(_hm(ms[0]),_hm(ms[-1])) if ms else ("–","–")
        det=""
        rws+=f'<tr style="background:{bg};"><td style="padding:9px 10px;border-bottom:1px solid {LINE};font-weight:600;">{dot}{E(a["name"])}{sub}</td><td align="center" style="padding:9px 6px;border-bottom:1px solid {LINE};white-space:nowrap;">{f_}</td><td align="center" style="padding:9px 6px;border-bottom:1px solid {LINE};white-space:nowrap;">{l_}</td><td align="right" style="padding:9px 10px;border-bottom:1px solid {LINE};font-weight:700;">{len(ms)}{det}</td></tr>'
    gaps=[b-a for a,b in zip(allm,allm[1:])]
    tot=[("First action (any app)",_hm(allm[0])),("Last action (any app)",_hm(allm[-1])),("Time between first and last",_dur(allm[-1]-allm[0])),
         ("Hours with activity",f'{len(hours)} hours'),("Longest break with no activity",_dur(max(gaps) if gaps else 0)),("Total actions",str(len(allm)))]
    tr="".join(f'<tr style="background:{SOFT if i%2 else "#fff"};"><td style="padding:10px 12px;border-bottom:1px solid {LINE};color:{GREY};">{a_}</td><td align="right" style="padding:10px 12px;border-bottom:1px solid {LINE};font-weight:700;">{b_}</td></tr>' for i,(a_,b_) in enumerate(tot))
    return f'''<div style="font-size:12px;color:{GREY};margin:0 0 6px;">Your activity by hour ({E(t["tz"])}). Each colour shows which app you used in that hour.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tl" style="table-layout:fixed;margin-bottom:6px;"><tr>{cells}</tr></table>
<div style="font-size:11px;color:{DARK};margin:0 0 14px;">{legend}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;margin-bottom:12px;">{hd}{rws}</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">{tr}</table>
<p style="margin:8px 0 0;font-size:11px;color:{GREY};line-height:1.5;">Zoho apps do not share login or screen time, so this is measured from the work you saved: CRM updates, notes, calls and deals, and Zoho Sign agreements sent. Time spent only reading is not counted. Document names are never included.</p>'''

# ---------------------------------------------------------------- PERSONAL TOUCH (added 30 Nov 2026)
import datetime as _dt
SIGN_NAME = "Mannveer Singh"
SIGN_TITLE = "CRM Administration"   # designation shown under the name
# (month, day, India?, Canada?, emoji, name, wish)  dates checked 30 Nov 2026; lunar dates are provisional
FEST = {
 "2026-12-25":("🎄","Christmas","Merry Christmas! Wishing you and your family peace and joy."),
 "2027-01-01":("🎉","New Year","Happy New Year! Let's make 2027 our best year yet."),
 "2027-01-13":("🔥","Lohri","Happy Lohri! May the bonfire bring warmth and success to your home."),
 "2027-01-14":("🪁","Makar Sankranti","Happy Makar Sankranti!"),
 "2027-01-15":("🙏","Guru Gobind Singh Ji Gurpurab","Warm wishes on Guru Gobind Singh Ji's Gurpurab."),
 "2027-01-26":("🇮🇳","Republic Day","Happy Republic Day!"),
 "2027-02-15":("🍁","Family Day (BC)","Happy Family Day! Enjoy the time with your loved ones."),
 "2027-03-22":("🎨","Holi","Happy Holi! Wishing you a colourful and joyful day."),
 "2027-03-26":("✝️","Good Friday","Wishing you a peaceful Good Friday."),
 "2027-04-14":("🌾","Vaisakhi","Happy Vaisakhi! May this harvest season bring growth for all of us."),
 "2027-05-24":("🍁","Victoria Day","Happy Victoria Day!"),
 "2027-07-01":("🇨🇦","Canada Day","Happy Canada Day!"),
 "2027-08-02":("🍁","BC Day","Happy BC Day!"),
 "2027-08-15":("🇮🇳","Independence Day","Happy Independence Day!"),
 "2027-08-17":("🪢","Raksha Bandhan","Happy Raksha Bandhan!"),
 "2027-09-06":("🍁","Labour Day","Happy Labour Day!"),
 "2027-10-09":("🏹","Dussehra","Happy Dussehra! May good always win."),
 "2027-10-11":("🦃","Thanksgiving","Happy Thanksgiving! Thank you for your hard work."),
 "2027-10-29":("🪔","Diwali & Bandi Chhor Divas","Happy Diwali and Bandi Chhor Divas! Wishing you light, happiness and prosperity."),
 "2027-11-14":("🙏","Guru Nanak Dev Ji Gurpurab","Warm wishes on Guru Nanak Dev Ji's Gurpurab."),
 "2027-12-25":("🎄","Christmas","Merry Christmas! Wishing you and your family peace and joy."),
}
def occasion(send_date, birthday=None, joined=None):
    """Return (emoji,title,text) for today or tomorrow, else None. Dates ISO yyyy-mm-dd."""
    if not send_date: return None
    d=_dt.date.fromisoformat(send_date)
    if birthday and birthday[5:]==send_date[5:]: return ("🎂","Happy Birthday","Wishing you a wonderful birthday and a great year ahead from all of us at Surrey Immigration.")
    if joined and joined[5:]==send_date[5:] and joined[:4]<send_date[:4]:
        n=int(send_date[:4])-int(joined[:4]); return ("🏅",f"{n} year{'s' if n>1 else ''} with Surrey",f"Happy work anniversary! Thank you for {n} year{'s' if n>1 else ''} of hard work with us.")
    if send_date in FEST: return FEST[send_date]
    t=(d+_dt.timedelta(days=1)).isoformat()
    if t in FEST: e,n,w=FEST[t]; return (e,f"{n} tomorrow",w)
    return None

MOOD_LINE = {
 "great":  "Excellent work yesterday. You were one of the strongest on the team. Keep this standard every day.",
 "steady": "Good, steady work yesterday. Here is your summary and where to focus today.",
 "support":"Yesterday was not your best day, but you are on the right track. Clear the items below first and today will be better.",
 "strict": "Your work yesterday was not acceptable. The items below were not done. They must be completed today, without excuses.",
}
def pick_mood(d):
    """great | steady | support | strict. Override with d['mood']."""
    if d.get("mood"): return d["mood"]
    k=d["kpis"]; lvl=d.get("mood_level", d.get("warning_level",0)); st=d.get("status","rem")
    if d.get("grace"): return "support"
    active = (k.get("calls_made",0)+k.get("notes",0)+k.get("calls_scheduled",0))
    if st=="warn" or lvl>=1 or active==0: return "strict"
    if st=="ok" and d.get("above_team_avg"): return "great"
    if st=="ok": return "steady"
    return "support"

def occasion_box(o, strict=False):
    e,t,w=o
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FFF8E6;border:1px solid #F3D9A4;border-radius:10px;margin:0 0 16px;">'
            f'<tr><td style="padding:12px 16px;font-size:14px;line-height:1.6;"><span style="font-size:22px;vertical-align:middle;">{e}</span> '
            f'<b style="color:#8A0F17;">{t}</b><br><span style="color:#374151;">{w}</span></td></tr></table>')


# ---------------------------------------------------------------- ATTENDANCE / JUSTIFICATION / TREND (added 5 Dec 2026)
def attendance_block(a, strict=False):
    """a: {status, first_in, last_out, worked, late_by, early_out, half_day, shift}. Times are display strings like '9:41 AM' or ''."""
    if not a: return ""
    fi, lo = a.get("first_in") or "", a.get("last_out") or ""
    miss_in, miss_out = not fi, not lo
    half = bool(a.get("half_day"))
    def cell(label, val, bad):
        col = RED if bad else GREEN
        icon = "✗" if bad else "✓"
        return (f'<td width="33%" align="center" style="padding:12px 6px;border:1px solid {LINE};border-top:4px solid {col};border-radius:10px;{FONT}">'
                f'<div style="font-size:11px;color:{GREY};font-weight:700;letter-spacing:.5px;">{label}</div>'
                f'<div style="font-size:19px;font-weight:800;color:{col};margin-top:4px;">{icon} {E(val or "Missing")}</div></td>')
    worked = a.get("worked") or ("0:00" if (miss_in or miss_out) else "")
    row = (cell("CHECK-IN", fi, miss_in) + '<td width="8"></td>' + cell("CHECK-OUT", lo, miss_out) + '<td width="8"></td>'
           + f'<td width="33%" align="center" style="padding:12px 6px;border:1px solid {LINE};border-top:4px solid {DEEP};border-radius:10px;{FONT}"><div style="font-size:11px;color:{GREY};font-weight:700;letter-spacing:.5px;">HOURS RECORDED</div><div style="font-size:19px;font-weight:800;color:{DEEP};margin-top:4px;">{E(worked or "–")}</div></td>')
    notes = []
    if a.get("late_by"): notes.append(f'Late by <b>{E(a["late_by"])}</b> (shift starts {E(a.get("shift_start", "9:30 AM"))}).')
    if a.get("early_out"): notes.append(f'Left <b>{E(a["early_out"])}</b> early.')
    html_ = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;"><tr>{row}</tr></table>'
    if notes: html_ += f'<p style="margin:8px 0 0;font-size:12.5px;color:{GREY};">{" ".join(notes)}</p>'
    if (miss_in or miss_out) and not half:
        what = "check in and did not check out" if (miss_in and miss_out) else ("check in" if miss_in else "check out")
        html_ += alert(f'<b style="color:{RED};">You did not {what} in Zoho People.</b> Your day shows 0 working hours.<br>'
                       f'<b>Reply to this email today with the reason</b>, and apply a regularization in Zoho People with the correct time. '
                       f'If this was an approved half day, mention it in your reply.')
    elif half:
        html_ += f'<p style="margin:8px 0 0;font-size:12.5px;color:{GREY};">Recorded as a half day.</p>'
    return h("🕘 Your attendance") + html_

def justification_block(j, first=""):
    """Shown when a counselor was present but retained 0 clients on the report day.
    j: {leads_assigned, leads_created, calls, notes, mtd, goal, closest[names]} (all optional)."""
    if not j: return ""
    la, lc, ca = j.get("leads_assigned"), j.get("leads_created"), j.get("calls")
    def stat(n, label, col):
        return (f'<td align="center" style="padding:10px 1px;background:#fff;border:1px solid {LINE};border-radius:8px;{FONT}">'
                f'<div style="font-size:20px;font-weight:800;color:{col};">{E(n)}</div><div style="font-size:10px;color:{GREY};margin-top:2px;line-height:1.25;">{label}</div></td>')
    stats = ""
    if la is not None:
        stats = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="6" style="table-layout:fixed;margin:10px 0 6px;"><tr>'
                 + stat(la, "Leads assigned", DEEP) + stat(lc or 0, "Leads created", DEEP) + stat(ca or 0, "Calls made", DEEP)
                 + stat(0, "Retained", RED) + '</tr></table>')
    parts = []
    if la is not None:
        parts.append(f"{la} lead{'s' if la != 1 else ''} assigned to you")
        if lc: parts.append(f"{lc} lead{'s' if lc != 1 else ''} you created")
    got = (" and ".join(parts)) if parts else "leads to work on"
    calls_txt = f" You made <b>{ca}</b> call{'s' if ca != 1 else ''}," if ca is not None else ""
    line = (f'Yesterday you had <b>{got}</b>.{calls_txt} but <b style="color:{RED};">no client was retained</b>.')
    mtd = ""
    if j.get("goal"):
        mtd = f'<br>This month so far: <b>{j.get("mtd", 0)}</b> retained of your target of <b>{j["goal"]}</b>.'
    near = ""
    if j.get("closest"):
        near = "<br>Clients closest to payment in your list: <b>" + ", ".join(E(x) for x in j["closest"][:3]) + "</b>."
    ask = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:10px;font-size:13px;line-height:1.6;">'
           f'<tr><td width="24" valign="top" style="color:{RED};font-weight:800;">1</td><td style="padding-bottom:6px;">Why was no payment confirmed yesterday?</td></tr>'
           f'<tr><td width="24" valign="top" style="color:{RED};font-weight:800;">2</td><td style="padding-bottom:6px;">Which clients will you retain this week? (names)</td></tr>'
           f'<tr><td width="24" valign="top" style="color:{RED};font-weight:800;">3</td><td>What is blocking them – documents, price, decision or follow-up – and what will you do today?</td></tr></table>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-left:5px solid {RED};border-radius:10px;background:#FDF2F2;">'
            f'<tr><td style="padding:16px 18px;{FONT}font-size:13.5px;line-height:1.7;">'
            f'<div style="font-size:15px;font-weight:800;color:{RED};">💬 Retainment check – justification needed</div>'
            f'{stats}{line}{mtd}{near}<br><b>Reply to this email today</b> and answer these 3 questions:{ask}</td></tr></table>')

def trend_chart(t):
    """t: last 6 working days, oldest first: [{day:'Mon', date:'30 Nov', leads:int, retained:int, calls:int}]."""
    if not t: return ""
    mx = max([x.get("leads", 0) for x in t] + [x.get("retained", 0) for x in t] + [1])
    LEADC, RETC = "#E8A0A8", GREEN
    cols = ""
    for x in t:
        last = x is t[-1]
        L, Rt = x.get("leads", 0), x.get("retained", 0)
        hl, hr = max(3, round(80 * L / mx)), max(3, round(80 * Rt / mx)) if Rt else 3
        bar = lambda n, hgt, col: (f'<td valign="bottom" align="center" style="padding:0 2px;width:50%;">'
                                   f'<div style="font-size:11px;font-weight:800;color:{col if n else GREY};">{n}</div>'
                                   f'<div style="height:{hgt}px;background:{col if n else "#EFE3E4"};border-radius:4px 4px 0 0;font-size:0;line-height:0;">&nbsp;</div></td>')
        cols += (f'<td valign="bottom" style="padding:0 3px;{FONT}">'
                 f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="height:104px;table-layout:fixed;"><tr>'
                 f'{bar(L, hl, RED if last else LEADC)}{bar(Rt, hr, RETC)}</tr></table>'
                 f'<div style="border-top:2px solid {DEEP if last else LINE};margin-top:0;padding-top:4px;text-align:center;">'
                 f'<div style="font-size:11px;font-weight:800;color:{DEEP if last else DARK};">{E(x["day"])}</div>'
                 f'<div style="font-size:10px;color:{GREY};">{E(x.get("date", ""))}</div></div></td>')
    tl = sum(x.get("leads", 0) for x in t); tr = sum(x.get("retained", 0) for x in t); tc = sum(x.get("calls", 0) for x in t)
    conv = round(100 * tr / tl) if tl else 0
    rows = "".join(f'<tr style="background:{PINK if x is t[-1] else (SOFT if i % 2 else "#fff")};"><td style="padding:7px 10px;border-bottom:1px solid {LINE};font-weight:{800 if x is t[-1] else 600};">{E(x["day"])} {E(x.get("date", ""))}{" (yesterday)" if x is t[-1] else ""}</td>'
                   f'<td align="center" style="padding:7px;border-bottom:1px solid {LINE};">{x.get("leads", 0)}</td>'
                   f'<td align="center" style="padding:7px;border-bottom:1px solid {LINE};">{x.get("calls", 0)}</td>'
                   f'<td align="center" style="padding:7px;border-bottom:1px solid {LINE};font-weight:800;color:{GREEN if x.get("retained") else GREY};">{x.get("retained", 0)}</td></tr>'
                   for i, x in enumerate(t))
    legend = (f'<span style="display:inline-block;width:10px;height:10px;background:{LEADC};border-radius:2px;vertical-align:middle;"></span> Leads you got &nbsp; '
              f'<span style="display:inline-block;width:10px;height:10px;background:{RETC};border-radius:2px;vertical-align:middle;"></span> Clients retained')
    return (h("📊 Your last 6 working days – leads vs retained") +
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;"><tr>{cols}</tr></table>'
            f'<div style="font-size:11.5px;color:{DARK};margin:8px 0 10px;">{legend}</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:12.5px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">'
            f'<tr style="{GRAD}color:#fff;"><td style="padding:8px 10px;font-weight:700;">Day</td><td align="center" style="padding:8px;font-weight:700;">Leads you got</td>'
            f'<td align="center" style="padding:8px;font-weight:700;">Calls</td><td align="center" style="padding:8px;font-weight:700;">Retained</td></tr>{rows}'
            f'<tr style="background:#fff;font-weight:800;"><td style="padding:8px 10px;">6-day total</td><td align="center">{tl}</td><td align="center">{tc}</td><td align="center" style="color:{GREEN};">{tr}</td></tr></table>'
            f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};">From {tl} lead{"s" if tl != 1 else ""} you retained {tr} client{"s" if tr != 1 else ""} = <b>{conv}%</b>. Leads you got = leads assigned to you that day.</p>')

# ---------------------------------------------------------------- DEADLINE RESULT + NEW TARGET (runbook 12.8)
GOLD, GOLD2 = "#F6C445", "#C98A00"

def _medal(icon, c1, c2, size=84):
    """Round medal graphic (pure HTML, no image, works when images are blocked)."""
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" align="center" style="margin:0 auto;"><tr>'
            f'<td class="medal" align="center" valign="middle" width="{size}" height="{size}" style="width:{size}px;height:{size}px;border-radius:50%;'
            f'background-color:{c1};background-image:radial-gradient(circle at 35% 30%,#FFFDF3 0%,{c1} 48%,{c2} 100%);'
            f'border:4px solid #fff;box-shadow:0 0 0 3px {c2};font-size:{size // 2}px;line-height:{size}px;">{icon}</td></tr></table>')

def _ribbon(text, bg):
    return (f'<div style="margin:12px 0 6px;"><span class="rib" style="display:inline-block;background:{bg};color:#fff;font-size:12px;'
            f'font-weight:800;letter-spacing:1.5px;padding:6px 16px;border-radius:999px;">{E(text)}</span></div>')

def _bar(done, extra, target, c1, c2="#F59E0B"):
    """Progress bar: done (c1) + waiting for confirmation (c2) out of the target."""
    tot = max(target, done + extra, 1)
    a = round(100 * min(done, tot) / tot); b = round(100 * min(extra, max(0, tot - done)) / tot) if extra else 0
    c = max(0, 100 - a - b)
    seg = lambda w, col: f'<td width="{w}%" style="width:{w}%;background:{col};height:14px;font-size:0;line-height:0;">&nbsp;</td>' if w else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-radius:7px;overflow:hidden;margin:10px 0 4px;table-layout:fixed;"><tr>'
            f'{seg(a, c1)}{seg(b, c2)}{seg(c, "#EFE3E4")}</tr></table>')

def _stats(items):
    """Row of number tiles: [(number, label, colour)]."""
    cells = "".join(f'<td align="center" class="stt" style="padding:10px 3px;background:#fff;border:1px solid {LINE};border-radius:8px;{FONT}">'
                    f'<div class="sn" style="font-size:20px;font-weight:800;color:{c};">{E(n)}</div>'
                    f'<div class="sl" style="font-size:10.5px;color:{GREY};margin-top:2px;line-height:1.3;">{l}</div></td>' for n, l, c in items)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="6" style="table-layout:fixed;margin:8px 0 6px;"><tr>{cells}</tr></table>'

def _deal_rows(reqs):
    r = ""
    for i, x in enumerate(reqs[:8]):
        st = E(x.get("status") or "Not checked yet") + (f' · {E(x["reason"])}' if x.get("reason") else "")
        r += (f'<tr style="background:{SOFT if i % 2 else "#fff"};"><td style="padding:8px 10px;border-bottom:1px solid {LINE};font-weight:600;">{E(x["name"])}'
              f'<div style="font-size:11px;font-weight:400;color:{AMBER};margin-top:2px;">Accounts: {st}</div></td>'
              f'<td align="right" style="padding:8px 10px;border-bottom:1px solid {LINE};white-space:nowrap;"><a href="{CRM_BASE}Deals/{E(x["id"])}" style="color:{RED};font-weight:700;text-decoration:none;">Open →</a></td></tr>')
    more = f'<tr><td colspan="2" style="padding:8px 10px;color:{GREY};font-size:12px;">+ {len(reqs) - 8} more in Zoho CRM</td></tr>' if len(reqs) > 8 else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;background:#fff;text-align:left;">'
            f'<tr style="{GRAD}color:#fff;"><td style="padding:8px 10px;font-weight:700;">Client – Initial Payment Request ticked, payment not confirmed</td><td></td></tr>{r}{more}</table>')

GFX = "https://raw.githubusercontent.com/mannveersingh/surrey-email-assets/main/graphics/"

def graphic(name, alt):
    """Full-width picture (repo folder graphics/). The text around it says the same, so a blocked image loses nothing."""
    return (f'<img src="{GFX}{name}.png" alt="{E(alt)}" width="560" style="display:block;width:100%;max-width:560px;height:auto;border:0;'
            f'border-radius:10px;margin:0 auto 12px;font:700 14px Arial,sans-serif;color:{DEEP};">')

def month_leads(m):
    """Leads of the month: received = clients + cold + still pending (result_day.lead_month)."""
    if not m: return ""
    return (f'<div style="font-size:15px;font-weight:800;color:{DEEP};margin-top:10px;">📥 Your leads in {E(m["month"])}</div>'
            + _stats([(m["received"], "Received", DEEP), (m["cold"], "Marked cold", AMBER), (m["clients"], "Became clients", GREEN), (m["pending"], "Still pending", RED)]))

def deadline_result_block(r, first="", manager="your branch manager", warning=None, pending_leads=0):
    """The result of a deadline target, in the first email after the deadline.
    r: {target, done, short, cat: achieved|pending|missed, requests[{name,id,status,reason}], start_label, deadline_label,
        leads, calls, work_days, zero_days, conv, calls_per_day, team_conv, team_calls_per_day}"""
    if not r: return ""
    tg, dn, sh, cat = r["target"], r["done"], r["short"], r["cat"]
    reqs = r.get("requests") or []
    period = f'{E(r["start_label"])} – {E(r["deadline_label"])}'
    big = lambda col: (f'<div style="margin:6px 0 0;"><span class="big" style="font-size:40px;font-weight:800;color:{col};">{dn}</span>'
                       f'<span style="font-size:18px;color:{GREY};font-weight:700;"> / {tg} retained</span></div>')
    if cat == "achieved":
        extra = f' · <b style="color:{GREEN};">{dn - tg} above target</b>' if dn > tg else ""
        inner = (graphic("target-achieved-v2", "🏆 Congratulations – target achieved!")
                 + f'<div style="font-size:20px;letter-spacing:6px;">🎉 ✨ 🎊 ✨ 🎉</div>' + _ribbon("TARGET ACHIEVED", GREEN)
                 + f'<div class="h1" style="font-size:26px;font-weight:800;color:{DEEP};margin-top:4px;">Congratulations, {E(first)}!</div>'
                 + big(GREEN) + f'<div style="font-size:12px;color:{GREY};">{period}{extra}</div>'
                 + f'<div style="font-size:22px;color:{GOLD2};letter-spacing:4px;margin-top:4px;">★★★★★</div>'
                 + _bar(dn, 0, tg, GREEN)
                 + f'<p style="margin:10px 0 0;font-size:14px;line-height:1.7;color:#374151;">You reached your retainment target for <b>{E(r["deadline_label"])}</b> – '
                   f'thank you for this result. You have shown the whole branch that it can be done. Keep the same daily habits '
                   f'(new leads called the same day, payment follow-ups every day) and achieve the next target in the same way.</p>'
                 + (f'<div style="height:12px;"></div>' + alert(f'{badge("ALL WARNINGS REMOVED", "ok")}<br><b>Because you completed your target, all your '
                         f'warnings have been removed.</b> Your warning level is now <b>0 of 4</b>. Well done.', "green") if r.get("cleared") else "")
                 + f'<p style="margin:10px 0 0;font-size:13px;color:#374151;">If anything is blocking a client, tell {E(manager)} (branch manager) the same day.</p>')
        return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:14px;border:2px solid #E9C46A;border-radius:14px;'
                f'background-color:#FFF9E6;background-image:linear-gradient(160deg,#FFF6D8 0%,#FFFFFF 55%,#EAF8EF 100%);">'
                f'<tr><td align="center" class="al" style="padding:18px 18px 16px;{FONT}">{inner}'
                f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};"><i>– Mannveer</i></p></td></tr></table>')
    if cat == "pending":
        n = len(reqs)
        inner = (_medal("⏳", "#FCD9A0", AMBER) + _ribbon("ALMOST THERE – PAYMENT CONFIRMATION PENDING", AMBER)
                 + f'<div class="h1" style="font-size:20px;font-weight:800;color:{DEEP};margin-top:4px;">Well done, {E(first)} – you are nearly there!</div>'
                 + big(AMBER) + f'<div style="font-size:12px;color:{GREY};">{period} · <b style="color:{AMBER};">{n} waiting for payment confirmation</b></div>'
                 + _bar(dn, n, tg, GREEN) + f'<div style="text-align:left;">{month_leads(r.get("month"))}</div>'
                 + f'<div style="font-size:11px;color:{GREY};text-align:left;">🟩 confirmed &nbsp; 🟧 Initial Payment Request ticked, waiting for accounts</div>'
                 + f'<p style="margin:10px 0 8px;font-size:14px;line-height:1.7;color:#374151;text-align:left;">You have <b>{dn}</b> confirmed of your <b>{tg}</b>. '
                   f'For <b>{n}</b> more client{"s" if n != 1 else ""} you ticked <b>Initial Payment Request</b>, but the payment is not confirmed yet. '
                   f'Once it is confirmed, your target is complete. Do this today:</p>'
                 + numbered([f"<b>Ask the accounts department to confirm the payment</b> of the client{'s' if n != 1 else ''} below.",
                             f"<b>Tell {E(manager)} (branch manager)</b> so the confirmation is followed up today.",
                             "If accounts marked <b>Payment Not Received</b> or <b>Not Clear</b>, send them the payment proof / screenshot and the reference number today."])
                 + _deal_rows(reqs))
        return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:14px;border:2px solid #F3C77A;border-radius:14px;'
                f'background-color:#FFF8EC;background-image:linear-gradient(160deg,#FFF1DA 0%,#FFFFFF 60%);">'
                f'<tr><td align="center" class="al" style="padding:18px 18px 16px;{FONT}">{inner}'
                f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};text-align:left;"><i>– Mannveer</i></p></td></tr></table>')
    # missed – strict, but it must push the person to finish the next target (Mannveer, 21 Dec 2026)
    pct = round(100 * dn / tg) if tg else 0
    m = r.get("month")
    pl = lambda n, w: f"<b>{n}</b> {w}{'' if n == 1 else 's'}"
    story = (f'In {E(m["month"])} you received {pl(m["received"], "lead")}. You marked <b>{m["cold"]}</b> cold, <b>{m["clients"]}</b> became clients and '
             f'<b>{m["pending"]}</b> {"is" if m["pending"] == 1 else "are"} still pending with you. ' if m else "")
    ask = (f'<p style="margin:8px 0 0;font-size:14px;line-height:1.7;color:#374151;">{story}Your target was <b>{tg}</b> retained and you completed <b>{dn}</b>.</p>'
           f'<p style="margin:8px 0 0;font-size:15px;line-height:1.6;font-weight:800;color:{RED};">Why is your target not complete? What is the problem?</p>')
    why = []
    if r.get("zero_days"):
        why.append(f"On <b>{r['zero_days']}</b> of {r['work_days']} working days, no client was retained.")
    tc = r.get("team_calls_per_day")
    if tc is not None and r["calls_per_day"] < tc:
        why.append(f"You made <b>{r['calls_per_day']}</b> calls per working day. Colleagues who achieved the target made <b>{tc}</b>.")
    else:
        why.append(f"You made <b>{r['calls']}</b> calls in this period ({r['calls_per_day']} per working day).")
    if r.get("conv") is not None and r.get("team_conv") is not None and r["conv"] < r["team_conv"]:
        why.append(f"<b>{r['conv']}%</b> of your leads became retained clients. For colleagues who achieved the target it was <b>{r['team_conv']}%</b>. "
                   f"Follow up each lead until the payment is confirmed.")
    if pending_leads:
        why.append(f"<b>{pending_leads}</b> of your leads still {'have' if pending_leads != 1 else 'has'} no call or note.")
    if reqs:
        why.append(f"<b>{len(reqs)}</b> payment request{'s are' if len(reqs) != 1 else ' is'} still not confirmed by accounts (listed below).")
    reply = ["<b>Why</b> was the target not completed?", "<b>What is the problem:</b> the leads, follow-up, documents, price or time?",
             "<b>Which clients will pay this week?</b> Give their names and the date for each one.",
             f"<b>What help do you need</b> from {E(manager)}?"]
    todo = [f"<b>Call your pending leads today</b>, starting with the clients who are closest to payment. Write a note after every call.",
            f"<b>Meet {E(manager)} (branch manager) today.</b> If you have any problem, tell {E(manager)} clearly so it can be solved.",
            "<b>Finish every task on time</b> and update the CRM the same day."]
    if reqs:
        todo.append(f"<b>Ask the accounts department and {E(manager)} to confirm the payment</b> of the client{'s' if len(reqs) != 1 else ''} below.")
    wline = (f'<div style="margin:10px 0 0;">{badge("+1 WARNING · NOW " + warning, "final" if "FINAL" in warning else "w")}</div>'
             f'<p style="margin:6px 0 0;font-size:13px;color:{RED};font-weight:700;">As informed before the deadline, you receive a warning for not completing this target.</p>'
             if warning else f'<p style="margin:10px 0 0;font-size:13px;color:{RED};font-weight:700;">This has been reported to management.</p>')
    head = lambda t: f'<div style="font-size:15px;font-weight:800;color:{DEEP};margin:12px 0 6px;">{t}</div>'
    inner = (graphic("target-missed-v2", "Target not achieved – please share the reason today") + _ribbon("TARGET NOT ACHIEVED", RED)
             + f'<div class="h1" style="font-size:19px;font-weight:800;color:{DEEP};margin-top:4px;">{E(first)}, your target for {E(r["deadline_label"])} was not achieved.</div>'
             + big(RED) + f'<div style="font-size:12px;color:{GREY};">{period} · <b style="color:{RED};">{sh} short</b> · {pct}%</div>'
             + _bar(dn, len(reqs), tg, RED) + wline
             + f'<div style="text-align:left;">{month_leads(m)}{ask}'
             + head("📉 What the numbers show") + numbered(why)
             + head("✍️ Reply to this email today") + numbered(reply)
             + head("✅ What you must do today") + numbered(todo)
             + (_deal_rows(reqs) if reqs else "")
             + alert(f'<b style="color:{GREEN};">You can complete the next target.</b> You were {pl(sh, "client")} short'
                     + (f', and you have {pl(m["pending"], "pending lead")} in your hands' if m and m["pending"] else "")
                     + f'. Work on them every day from today, and take help from {E(manager)} early – not on the last day.', "green") + '</div>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:14px;border:2px solid {RED};border-radius:14px;'
            f'background-color:#FDF2F2;background-image:linear-gradient(170deg,#FCE4E6 0%,#FFFFFF 45%);">'
            f'<tr><td align="center" class="al" style="padding:18px 18px 16px;{FONT}">{inner}'
            f'<p style="margin:8px 0 0;font-size:12px;color:{GREY};text-align:left;"><i>– Mannveer</i></p></td></tr></table>')

def day_track(days, per_day):
    """Graphic: one tile per working day up to the deadline with the daily number to retain."""
    if not days: return ""
    cells = "".join(f'<td align="center" class="trk" style="padding:6px 1px;background:{"#FDE7E9" if i == 0 else "#fff"};border:1px solid {LINE};border-radius:8px;{FONT}">'
                    f'<div style="font-size:10px;font-weight:800;color:{DEEP};">{E(x["d"])}</div><div style="font-size:9.5px;color:{GREY};">{E(x["n"])}</div>'
                    f'<div style="font-size:13px;font-weight:800;color:{GREEN};margin-top:2px;">{per_day}</div></td>' for i, x in enumerate(days))
    flag = f'<td align="center" class="trk" style="padding:6px 1px;{FONT}font-size:20px;">🏁</td>'
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="3" style="table-layout:fixed;margin:10px 0 2px;"><tr>{cells}{flag}</tr></table>'
            f'<div style="font-size:11px;color:{GREY};">Green number = clients to retain that day to finish on time.</div>')

def deadline_block(t):
    """Short deadline target (e.g. 17 retained by 10 Dec). t: {target, done, deadline_label, days_left, need, per_day, final,
    new (first email of a new target), days[{d, n}] (working days to the deadline), start_label}"""
    if not t: return ""
    if t.get("new") and not t.get("final"):
        tg, dl, pdv = t["target"], t.get("days_left", 0), t.get("per_day", 0)
        tips = ["<b>Know your number every morning:</b> " + (f"{pdv} retained per day" if pdv else "your daily number") + " – check it before your first call.",
                "<b>Start with clients closest to payment:</b> follow up every signed agreement and every client waiting to pay, every day.",
                "<b>Tick Initial Payment Request the same day the client pays</b> and send the payment proof to accounts, so it is confirmed quickly.",
                "<b>Call every new lead within 1 hour</b> and ask each interested client for a clear decision date."]
        return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:14px;border:2px solid {RED};border-radius:14px;background:#fff;">'
                f'<tr><td class="px" style="{GRAD}padding:14px 18px;border-radius:12px 12px 0 0;{FONT}color:#fff;">'
                f'<div style="font-size:11px;letter-spacing:2px;font-weight:800;color:#FFD6D8;">🚀 YOUR NEW RETAINMENT TARGET</div>'
                f'<div class="h1" style="font-size:22px;font-weight:800;margin-top:4px;">{tg} clients by {E(t["deadline_label"])}</div>'
                f'<div style="font-size:12.5px;color:#FFE3E4;margin-top:2px;">From {E(t.get("start_label", ""))} · {dl} working day{"s" if dl != 1 else ""} · about <b style="color:#fff;">{pdv} per day</b></div></td></tr>'
                f'<tr><td class="al" style="padding:12px 16px 14px;{FONT}">{day_track(t.get("days"), pdv)}'
                f'<div style="font-size:14px;font-weight:800;color:{DEEP};margin:12px 0 6px;">💡 How to reach it easily</div>{numbered(tips)}'
                f'<p style="margin:4px 0 0;font-size:13px;font-weight:700;color:{RED};">If this target is not achieved by {E(t["deadline_label"])}, management will take action or issue a warning.</p>'
                f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};"><i>You can do this. – Mannveer</i></p></td></tr></table>')
    tg, dn = t["target"], t.get("done", 0); need = max(0, tg - dn)
    pct = round(100 * dn / tg) if tg else 0
    hit = need == 0
    col = GREEN if hit else RED
    bg, bd = ("#EEFAF2", GREEN) if hit else ("#FDF2F2", RED)
    dl = t.get("days_left", 0); pdv = t.get("per_day", 0)
    if hit:
        msg = (f"<b>Target achieved – well done.</b> You have retained <b>{dn}</b> against your target of <b>{tg}</b> "
               f"for {E(t['deadline_label'])}. Keep going – every extra client counts.")
    elif t.get("final"):
        msg = (f"<b>Target NOT achieved.</b> You retained <b>{dn}</b> of <b>{tg}</b> by {E(t['deadline_label'])}. "
               f"As informed, this has been reported to management for action or a warning.")
    else:
        msg = (f"You must retain <b>{tg}</b> clients by <b>{E(t['deadline_label'])}</b>. So far: <b>{dn}</b>. "
               f"You still need <b>{need}</b> in <b>{dl}</b> working day{'s' if dl != 1 else ''} – that is <b>{pdv} per day</b>.<br>"
               f"<b style=\"color:{RED};\">If this target is not achieved by {E(t['deadline_label'])}, management will take action or issue a warning.</b>")
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:2px solid {bd};border-radius:12px;background:{bg};margin-top:14px;">'
            f'<tr><td style="padding:14px 16px;{FONT}">'
            f'<div style="font-size:11px;letter-spacing:1px;font-weight:800;color:{col};">🎯 RETAINMENT TARGET – BY {E(t["deadline_label"]).upper()}</div>'
            f'<div style="margin:4px 0 6px;"><span style="font-size:32px;font-weight:800;color:{col};">{dn}</span>'
            f'<span style="font-size:17px;color:{GREY};font-weight:700;"> / {tg} retained</span> <span style="font-size:12px;font-weight:800;color:{col};">{pct}%</span>'
            + (f' &nbsp;<span style="display:inline-block;background:{RED};color:#fff;font-size:11px;font-weight:800;padding:3px 9px;border-radius:999px;">{dl} DAY{"S" if dl != 1 else ""} LEFT</span>' if not hit and not t.get("final") else "")
            + f'</div><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="background:#EFE3E4;border-radius:7px;height:12px;font-size:0;line-height:0;">'
            f'<div style="width:{max(2, min(pct, 100))}%;background:{col};height:12px;border-radius:7px;"></div></td></tr></table>'
            f'<p style="margin:10px 0 0;font-size:13.5px;line-height:1.65;color:#374151;">{msg}</p>'
            f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};"><i>– Mannveer</i></p></td></tr></table>')

def target_note(pr, strict=False):
    """Short coaching note from Mannveer that helps the person reach their monthly target."""
    goal = pr.get("my_goal"); mtd = pr.get("my_mtd", 0)
    if not goal: return ""
    need = pr.get("need", max(0, goal - mtd)); dl = pr.get("days_left"); pd = pr.get("per_day")
    if need <= 0:
        txt = (f"You have reached your target of <b>{goal}</b> this month – well done. Every extra client now lifts the branch total, "
               f"so keep following up the clients who are close to paying.")
    else:
        pace = f" in <b>{dl}</b> working day{'s' if dl != 1 else ''} – that is <b>{pd} per day</b>" if dl else ""
        txt = (f"You need <b>{need}</b> more retained to reach your target of <b>{goal}</b>{pace}. "
               f"To get there: call every new lead within 1 hour, follow up today with every client whose payment is pending, "
               f"and ask each interested client for a clear decision date.")
        if strict:
            txt += " I will check your progress against this number every day."
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:10px;background:#FFF8E6;border:1px solid #F3D9A4;border-radius:10px;">'
            f'<tr><td style="padding:12px 14px;{FONT}font-size:13px;line-height:1.65;color:#374151;">'
            f'<b style="color:{DEEP};">✍️ Note from Mannveer</b><br>{txt}<br><i style="color:{GREY};">– Mannveer</i></td></tr></table>')

def goal_ring(my, goal, label="Your monthly target", pr=None, strict=False):
    if not goal: return ""
    pct = round(100 * my / goal) if goal else 0
    col = GREEN if pct >= 100 else (AMBER if pct >= 50 else RED)
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid {LINE};border-radius:12px;"><tr><td style="padding:14px 16px;{FONT}">'
            f'<div style="font-size:11px;letter-spacing:1px;font-weight:700;color:{GREY};">{E(label).upper()}</div>'
            f'<div style="margin:4px 0;"><span style="font-size:30px;font-weight:800;color:{col};">{my}</span><span style="font-size:16px;color:{GREY};font-weight:700;"> / {goal} retained</span> <span style="font-size:12px;font-weight:800;color:{col};">{pct}%</span></div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="background:#EFE3E4;border-radius:7px;height:12px;font-size:0;line-height:0;"><div style="width:{max(2,min(pct,100))}%;background:{col};height:12px;border-radius:7px;"></div></td></tr></table>'
            f'{target_note(pr or {"my_goal": goal, "my_mtd": my}, strict)}'
            f'</td></tr></table>')

# ---------------------------------------------------------------- STAFF
def staff_email(d):
    k = d["kpis"]; lvl = d.get("warning_level",0); status = d.get("status","rem")  # ok | rem | warn
    cards = [(k["leads_assigned"],"Leads assigned",DEEP),(k["calls_made"],"Calls made",GREEN if k["calls_made"] else RED),
             (k["calls_scheduled"],"Calls scheduled",GREEN if k["calls_scheduled"] else RED),(k["notes"],"Notes added",GREEN if k["notes"] else RED),
             (k["overdue"],"Overdue tasks",RED if k["overdue"] else GREEN)]
    body = kpis(cards)
    if "leads_created" in k:
        pos=lambda v:(GREEN if v else GREY)
        body = kpis(cards, [(k["leads_created"],"Leads created",DEEP),(k["tasks_created"],"Tasks created",DEEP),
                      (k["converted"],"Converted",pos(k["converted"])),(k["retained"],"Retained",pos(k["retained"])),
                      (k["crm_actions"],"CRM actions",DEEP)])
    intro = d.get("intro") or ""
    if status=="ok" and lvl:
        left = max(0, int(d.get("clean_reset") or 30) - int(d.get("clean_days") or 0))
        box = alert(f'{badge("NO NEW MISS TODAY","ok")} &nbsp;{badge(LEVEL_TXT[min(lvl,5)], "final" if lvl>=4 else "w")}'
                    f'<br><b>Your warning level is still {min(lvl,4)} of 4.</b> No new serious miss on this day – well done. '
                    f'The warning stays until you have <b>{int(d.get("clean_reset") or 30)} clean working days in a row</b>'
                    f' ({int(d.get("clean_days") or 0)} done, {left} to go). One more serious miss moves you to the next level.')
    elif status=="ok":
        box = alert(f'{badge("ALL CLEAR","ok")} &nbsp;<b>Great work. No pending items.</b><br>Warning level: <b>{lvl} of 4</b>', "green")
    else:
        lab = "REMINDER" if lvl==0 else LEVEL_TXT[lvl]
        kind = "rem" if lvl==0 else ("final" if lvl==4 else "w")
        box = alert(f'{badge(lab,kind)} &nbsp;<b>Warning level: {lvl} of 4</b><br>{d.get("status_text","")}')
    mood = pick_mood(d); strict = mood=="strict"
    if not intro: intro = MOOD_LINE[mood]
    occ = occasion(d.get("send_date"), d.get("birthday"), d.get("joined"))
    greet = f'<b>{E(d["first_name"])}</b>,' if strict else f'Hi <b>{E(d["first_name"])}</b>,'
    wb = d.get("welcome_back")
    if wb:
        greet = f'Welcome back, <b>{E(d["first_name"])}</b>!'
        intro = f'You were away {E(wb.get("away",""))}. Here is what came in while you were away and where to start.'
    body += section((occasion_box(occ) if occ else "") + f'<p style="margin:0 0 14px;">{greet}</p><p style="margin:0 0 16px;">{intro}</p>{box}'
                    + deadline_result_block(d.get("deadline_result"), d.get("first_name", ""), d.get("manager_first") or "your branch manager",
                                            d.get("deadline_warning"), len(d.get("pending") or []))
                    + deadline_block(d.get("deadline_target")))
    if d.get("attendance"):
        body += section(attendance_block(d["attendance"], strict))
    if d.get("justify"):
        body += section(justification_block(d["justify"], d.get("first_name","")))
    if wb and wb.get("came_in"):
        body += section(h("📥 While you were away") + numbered(wb["came_in"]))
    if d.get("week"):
        w=d["week"]
        rows="".join(f'<tr style="background:{SOFT if i%2 else "#fff"};"><td style="padding:8px 10px;border-bottom:1px solid {LINE};font-weight:600;">{E(r["day"])}</td><td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{r["leads"]}</td><td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{r["calls"]}</td><td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{r["notes"]}</td><td align="center" style="padding:8px;border-bottom:1px solid {LINE};">{r["retained"]}</td></tr>' for i,r in enumerate(w["days"]))
        tot=w["totals"]
        rows+=f'<tr style="background:{PINK};font-weight:800;"><td style="padding:9px 10px;">Week total</td><td align="center">{tot["leads"]}</td><td align="center">{tot["calls"]}</td><td align="center">{tot["notes"]}</td><td align="center">{tot["retained"]}</td></tr>'
        tbl=f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;"><tr style="{GRAD}color:#fff;"><td style="padding:9px 10px;font-weight:700;">Day</td><td align="center" style="font-weight:700;">Leads</td><td align="center" style="font-weight:700;">Calls</td><td align="center" style="font-weight:700;">Notes</td><td align="center" style="font-weight:700;">Retained</td></tr>{rows}</table>'
        body += section(h(f"📅 Your week · {E(w.get('label',''))}") + tbl + (f'<p style="margin:10px 0 0;font-size:13px;">{w["verdict"]}</p>' if w.get("verdict") else ""))
    pr = d.get("progress") or {}
    chips=[]
    if pr.get("clean_streak",0)>=2 and not strict: chips.append(f'🔥 <b>{pr["clean_streak"]} clean days in a row</b>')
    if pr.get("best_week") and not strict: chips.append('🏆 <b>Your best week this month</b>')
    if pr.get("my_mtd") is not None and pr.get("target") and not pr.get("my_goal"):
        share=round(100*pr["my_mtd"]/pr["target"]) if pr["target"] else 0
        chips.append(f'🎯 You have retained <b>{pr["my_mtd"]}</b> this month = <b>{share}%</b> of the {E(pr.get("branch",""))} target ({pr["target"]})')
    if pr.get("note"): chips.append(pr["note"])
    if chips:
        body += section(h("📈 Your progress", GREEN if not strict else DEEP) + "<br>".join(chips))
    if pr.get("my_goal"):
        body += section(goal_ring(pr.get("my_mtd", 0), pr["my_goal"], pr=pr, strict=strict))
    if d.get("trend"):
        body += section(trend_chart(d["trend"]))
    CF = d.get("call_first") or []
    if CF:
        rows=[(c["name"], c.get("why",""), CRM_BASE+c.get("module","Leads")+"/"+c["id"]) for c in CF[:3]]
        bt = f'<p style="margin:10px 0 0;font-size:13px;">⏰ <b>Best time to call:</b> {E(d["best_time"])}</p>' if d.get("best_time") else ""
        body += section(h("🎯 Call these 3 first today") + link_table(("Lead","Why first"), rows) + bt)
    t = d["time"]
    if t.get("apps"):
        body += section(h("⏱ Your time across Zoho apps") + multi_app_time(t))
    elif not t.get("actions"):
        tsec = alert('<b style="color:'+RED+';">No CRM activity was recorded on this day.</b><br>No lead was updated, and no note, call, task or deal was saved under your name.')
        body += section(h("⏱ Your time on CRM") + tsec)
    else:
        hrs=set(t["active_hours"]); lo=min(9,min(hrs)); hi=max(19,max(hrs))
        strip="".join(f'<td align="center" style="padding:0 1px;"><div style="height:16px;border-radius:3px;background:{RED if h in hrs else "#EFE3E4"};"></div><div style="font-size:10px;color:{GREY};margin-top:3px;">{(h-1)%12+1}{"a" if h<12 else "p"}</div></td>' for h in range(lo,hi+1))
        rows=[("First CRM action",t["first"]),("Last CRM action",t["last"]),("Time between first and last",t["span"]),
              ("Hours with CRM activity",f'{len(hrs)} hours'),("Longest break with no activity",t["longest_gap"]),
              ("Total CRM actions",f'{t["actions"]} <span style="font-weight:400;color:{GREY};font-size:12px;">({t["breakdown"]})</span>')]
        tr="".join(f'<tr style="background:{SOFT if i%2 else "#fff"};"><td style="padding:10px 12px;border-bottom:1px solid {LINE};color:{GREY};">{a_}</td><td align="right" style="padding:10px 12px;border-bottom:1px solid {LINE};font-weight:700;">{b_}</td></tr>' for i,(a_,b_) in enumerate(rows))
        tsec = f'''<div style="font-size:12px;color:{GREY};margin:0 0 6px;">Your CRM activity by hour ({t["tz"]}). Red = you saved something in CRM that hour.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tl" style="table-layout:fixed;margin-bottom:12px;"><tr>{strip}</tr></table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;border:1px solid {LINE};border-radius:8px;border-collapse:separate;overflow:hidden;">{tr}</table>'''
        body += section(h("⏱ Your time on CRM") + tsec + f'<p style="margin:8px 0 0;font-size:11px;color:{GREY};line-height:1.5;">Zoho CRM does not share login times, so this is measured from the work you saved in CRM: lead updates, notes, calls, tasks and deals. Time spent only reading records is not counted.</p>')
    if d.get("done"):
        body += section(h("👍 What you did well", GREEN) + numbered(d["done"]))
    if d.get("tips"):
        body += section(h("💡 Your plan for today") + numbered(d["tips"]))
    if d.get("incorrect"):
        body += section(h("⚠️ Things that are not correct", RED) + numbered(d["incorrect"]))
    if status != "ok":
        body += section(h("✅ What to do today") + numbered([
            "<b>Call every pending lead below</b> and log the call in CRM.",
            "If the client doesn't answer, <b>schedule a follow-up call</b> in CRM.",
            "<b>Add a note</b> with the outcome or the reason there was no contact.",
            "Close or reschedule every <b>overdue task</b>."]))
    P = d.get("pending",[])
    if P:
        cap = int(d.get("pending_cap", 40))   # keep emails under ~45 KB (runbook 5.7)
        rows = [(p["name"], f'{p.get("source","")} · {p.get("arrived","")}', CRM_BASE+"Leads/"+p["id"]) for p in P[:cap]]
        body += section(h(f"📋 Pending leads ({len(P)}): no call, note or scheduled call", RED) + link_table(("Lead","Source · Arrived"), rows, max(0,len(P)-cap)))
    O = d.get("overdue_items",[])
    if O:
        rows = [(o["subject"], f'Due {o["due"]} · {o["days"]} day(s) late', CRM_BASE+o.get("module","Tasks")+"/"+o["id"]) for o in O]
        body += section(h(f"⏰ Overdue items ({len(O)})", RED) + link_table(("Item","Due"), rows))
    body += section(h("ℹ️ How warnings work") + f'<p style="margin:0;font-size:13px;color:#374151;">A warning is issued only for a <b>serious miss</b>: a lead with no call, note or scheduled call after <b>24 hours</b>, or a task or call more than <b>2 days overdue</b>. Repeating serious misses after being told moves you up the scale:</p>' + ladder(lvl if lvl else None))
    body += section(f'<table role="presentation" cellpadding="0" cellspacing="0" align="center"><tr><td class="btn" style="{GRAD}border-radius:8px;"><a href="{CRM_BASE}Leads" style="display:inline-block;padding:13px 28px;color:#fff;font-weight:700;font-size:14px;text-decoration:none;{FONT}">Open my leads in Zoho CRM</a></td></tr></table>', "18px 28px")
    body += section(f'<p style="margin:0;font-size:13px;color:#374151;">If anything here is wrong (for example, you called from your phone but didn\'t log it), reply to this email today and it will be corrected.</p><p style="margin:16px 0 6px;font-size:13px;font-style:italic;color:#374151;">{d.get("signoff") or ""}</p><p style="margin:10px 0 22px;font-size:13px;">Regards,<br><b>{SIGN_NAME}</b><br><span style="color:{GREY};">{SIGN_TITLE} · Surrey Immigration Consultancy</span></p>', "6px 28px 4px")
    return shell("Daily CRM Activity Report", f'{E(d["full_name"])} · {E(d["date_label"])}', body)

# ---------------------------------------------------------------- BOSS
def st(code):
    return {"top":badge("TOP PERFORMER","ok"),"ok":badge("ON TRACK","ok"),"good":badge("GOOD START","ok"),"new":badge("NEW","info"),
            "rem":badge("REMINDER","rem"),"w1":badge("WARNING 1","w"),"w2":badge("WARNING 2","w"),"w3":badge("WARNING 3","w"),
            "w4":badge("FINAL WARNING","final"),"review":badge("MANAGEMENT REVIEW","review"),"none":badge("NO ACTIVITY","info"),
            "noleads":badge("NO LEADS","info"),"absent":badge("ABSENT / LEAVE","info")}.get(code, badge(code,"info"))

def team_table(rows):
    HIDE=(0,3,5)
    heads=["Role","Leads","Calls","Overdue","Converted","CRM time"]
    th="".join(f'<td align="{"left" if j==0 else "center"}" {"class=hm " if j in HIDE else ""}style="padding:9px 8px;font-weight:700;">{x}</td>' for j,x in enumerate(heads))
    out=""
    for i,r in enumerate(rows):
        vals=[r["role"],r["leads_in"],r["calls"],r["overdue"],r["converted"],f'<span class="nw" style="white-space:nowrap">{E(r["crm_time"])}</span>']
        bg = "#FDF2F2" if r["status"] in ("w1","w2","w3","w4","review") else (SOFT if i%2 else "#fff")
        cells="".join(f'<td align="{"left" if j==0 else "center"}" {"class=hm " if j in HIDE else ""}style="padding:8px;border-bottom:1px solid {LINE};{"color:"+GREY+";font-size:11px;" if j==0 else ""}">{v if j==5 else E(v)}</td>' for j,v in enumerate(vals))
        out+=f'<tr style="background:{bg};"><td style="padding:8px;border-bottom:1px solid {LINE};font-weight:600;">{E(r["name"])}</td>{cells}<td style="padding:8px;border-bottom:1px solid {LINE};">{st(r["status"])}</td></tr>'
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="tbl tbw" style="font-size:12px;border:1px solid {LINE};border-collapse:separate;border-radius:8px;overflow:hidden;">
<tr style="{GRAD}color:#fff;"><td style="padding:9px 8px;font-weight:700;">Team member</td>{th}<td style="padding:9px 8px;font-weight:700;">Status</td></tr>{out}</table>'''

def card_row(cards):
    """cards: [(class, top colour, padding, inner html)] -> ONE table row, so every card has the same height in every
    mail app (Mannveer 16 Dec 2026: no uneven boxes). Same look as the old inline-block cards: 2 or 3 per row, phones too."""
    n = len(cards); w = 31.9 if n >= 3 else 48.5; gap = (100 - n * w) / max(n - 1, 1)
    tds = []
    for i, (cls, col, pad, inner) in enumerate(cards):
        if i: tds.append(f'<td style="width:{gap:.1f}%;font-size:0;">&nbsp;</td>')
        tds.append(f'<td class="{cls}" valign="top" style="width:{w}%;box-sizing:border-box;background:#fff;border:1px solid {LINE};'
                   f'border-top:4px solid {col};border-radius:10px;padding:{pad};text-align:left;vertical-align:top;{FONT}">{inner}</td>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:separate;table-layout:fixed;'
            f'margin:0 0 10px;"><tr>{"".join(tds)}</tr></table>')

def office_card(o, third=False):
    """One office card as a card_row() entry."""
    color, bg = {"HIGH PRIORITY":(RED,"#FDE4E6"),"WATCH":(AMBER,"#FFF6E8"),"STABLE":(GREEN,"#E7F7EE")}.get(o["verdict"],(GREY,"#EEF0F2"))
    r = "".join(f'<tr><td style="padding:6px 4px 6px 0;color:{GREY};font-size:11.5px;border-bottom:1px solid {LINE};">{E(k)}</td><td align="right" style="padding:6px 0;font-weight:700;font-size:12px;border-bottom:1px solid {LINE};white-space:nowrap;">{E(v)}</td></tr>' for k,v in o["rows"])
    inner = f'''<div style="font-size:15px;font-weight:800;color:{DEEP};">{o["flag"]} {E(o["name"])}</div>
<div style="margin:6px 0 10px;"><span style="display:inline-block;background:{bg};color:{color};font-size:10.5px;font-weight:800;padding:3px 8px;border-radius:999px;line-height:1.3;">{E(o["verdict"])}</span></div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{r}</table>'''
    return ("third" if third else "half", color, "14px 10px" if third else "14px 16px", inner)

def target_cards(T, month_label):
    """T: [{flag, name, target, mtd, day, days_left, needed_per_day, on_pace}]"""
    cards=[]
    for t in T:
        pct = round(100*t["mtd"]/t["target"]) if t["target"] else 0
        col = GREEN if t["on_pace"] else (AMBER if pct >= 50 else RED)
        tag = badge("ON PACE","ok") if t["on_pace"] else badge("BEHIND PACE","w")
        cards.append(("third", col, "14px 10px 12px", f'''<div style="font-size:14px;font-weight:800;color:{DEEP};">{t["flag"]} {E(t["name"])}</div>
<div style="margin:8px 0 2px;"><span style="font-size:26px;font-weight:800;color:{col};">{t["mtd"]}</span><span style="font-size:14px;color:{GREY};font-weight:700;"> / {t["target"]}</span></div>
<div style="font-size:11px;color:{GREY};margin-bottom:6px;">retained in {E(month_label)} · {pct}%</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="background:#EFE3E4;border-radius:6px;height:10px;font-size:0;line-height:0;"><div style="width:{max(2,min(pct,100))}%;background:{col};height:10px;border-radius:6px;"></div></td></tr></table>
<div style="font-size:12px;line-height:1.6;margin-top:8px;color:#374151;">On report day: <b>{t["day"]}</b> retained<br>Still needed: <b>{max(0,t["target"]-t["mtd"])}</b><br>Pace needed: <b>{t["needed_per_day"]}/day</b> · {t["days_left"]} working day(s) left</div>
<div style="margin-top:8px;">{tag.replace("white-space:nowrap;", "line-height:1.3;").replace("letter-spacing:.5px;", "")}</div>'''))
    tot_t = sum(t["target"] for t in T); tot_m = sum(t["mtd"] for t in T)
    tp = round(100*tot_m/tot_t) if tot_t else 0
    return (card_row(cards) +
            f'<p style="margin:4px 0 0;font-size:13px;line-height:1.7;"><b>All offices: {tot_m} / {tot_t}</b> retained ({tp}%). '
            f'Retained = Initial Payment Confirmation "Yes" with Date Confirmation in this month, credited to the branch of the deal’s Counselor Owner.</p>')

def boss_email(d):
    k=d["kpis"]
    body = kpis([(k.get("leads_assigned", k.get("new_leads")),"Leads assigned",DEEP),(k["calls"],"Calls completed",DEEP),(k["converted"],"Converted to deals",GREEN),(k["retained"],"Retained (paid)",GREEN),(k["warnings"],"Warnings issued",AMBER)])
    body += section(f'''<p style="margin:0 0 12px;">Dear Boota Sir and Gurjot Sir,</p>
<p style="margin:0 0 14px;">Here is today's Zoho CRM performance report for the sales team. Each team member will also get their own email tomorrow morning (India 9:30 AM IST, Canada 9:30 AM PT) with their pending leads and direct CRM links.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{SOFT};border:1px solid {LINE};border-radius:8px;"><tr><td style="padding:12px 14px;font-size:12px;line-height:1.7;">
<b style="color:{DEEP};">Roles covered in this report</b><br>🇮🇳 <b>India</b> (IST): Counselor · OTC<br>🇨🇦 <b>Canada</b> (PT): Manager Canada Team · Sales Canada Team</td></tr></table>''')
    body += section(alert('<b style="color:'+RED+';font-size:14px;">⚡ Decisions needed today</b><br>' + "<br>".join(f"<b>{i}.</b> {t}" for i,t in enumerate(d["decisions"],1))))
    if d.get("deadline_blocks") or d.get("manager_review"):
        import email_engine_extra as EX      # lazy: email_engine_extra imports this file
        body += EX.boss_deadline_section(d.get("deadline_blocks") or []) + EX.manager_review_section(d.get("manager_review") or [])
    if d.get("targets"):
        body += section(h(f"🏁 Monthly retainment targets – {E(d.get('month_label',''))}") + target_cards(d["targets"], d.get("month_label","")) + (f'<p style="margin:6px 0 0;font-size:12px;color:{GREY};">{d["target_note"]}</p>' if d.get("target_note") else ""))
    body += section(h("🎯 Which office needs more focus") + card_row([office_card(o, len(d["offices"])==3) for o in d["offices"]]) + f'<p style="margin:4px 0 0;font-size:13px;line-height:1.7;">{d["focus_text"]}</p>')
    body += section(h("🇮🇳 India team scorecard (IST)") + team_table(d["india"]) + f'<p style="margin:6px 0 0;font-size:11px;color:{GREY};">Converted = new deals created that day. Retained = Initial Payment Confirmation "Yes" with Date Confirmation that day (by Counselor Owner). CRM time = first to last CRM action.</p>')
    body += section(h("🇨🇦 Canada team scorecard (PT)") + team_table(d["canada"]))
    body += section(h("💡 Key insights") + numbered(d["insights"]))
    rep = d.get("repeat") or []
    body += section(h("🔁 Repeated mistakes after being told") + (numbered(rep) if rep else f'<p style="margin:0;font-size:13px;color:#374151;">No one repeated a mistake after a reminder or warning.</p>'))
    if d.get("termination"):
        body += section(alert('<b style="color:'+RED+';font-size:14px;">🛑 Termination</b><br>' + "<br>".join(d["termination"])))
    body += section(f'<p style="margin:6px 0 22px;font-size:13px;">Regards,<br><b>Mannveer Singh</b><br><span style="color:{GREY};">CRM Administration · Surrey Immigration Consultancy</span></p>')
    return shell("Daily Sales Team CRM Report", E(d["date_label"]), body, 680)

if __name__ == "__main__":
    mode, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    data = json.load(open(src))
    if mode == "staff":
        os.makedirs(out, exist_ok=True)
        for u in data["staff"]:
            u.setdefault("date_label", data.get("date_label",""))
            open(os.path.join(out, f'{u["user_id"]}.html'),"w").write(staff_email(u))
        print(f'{len(data["staff"])} staff emails written to {out}')
    else:
        open(out,"w").write(boss_email(data)); print("boss email written to", out)
