from audit_lib import *
for t in ("boss","filing","filing_4pm","filing_head","filing_evening","marketing"): build(t)
def sec(f):
    try: f()
    except BaseException: out.append(traceback.format_exc()[-1500:])
cfg,z=base(); allu={u["id"]:u for u in z.users("AllUsers")}; ist=ZoneInfo("Asia/Kolkata")
def boss():
    d=next(x for t,n,x in got if n=="boss_email"); now=datetime.now(ZoneInfo("America/Vancouver")); day=SN.boss_day(now); eq("boss day",d["date_label"],RUN.label(day))
    tot=collections.Counter()
    for off in ("india","canada"):
        R=Raw(cfg,z,off,day); roles=cfg["offices"][off]["roles"]; oos=set(cfg["out_of_scope_users"]); kar=set(cfg["branches"]["karnal"])
        every={i for i,u in allu.items() if (u.get("role") or {}).get("id") in roles and i not in oos}; act={i for i in every if allu[i]["status"]=="active"}
        eq(f"boss {off} people",{r["id"] for r in d[off]},act)
        for r in d[off]:
            w=R.user(r["id"])
            for a,b in (("leads_in","leads_assigned"),("calls","calls_made"),("converted","converted"),("retained","retained")): eq(f"boss {r['name']} {a}",r[a],w[b]); tot[b]+=w[b]
        for name,f in ((("Ludhiana",lambda i:i not in kar),("Karnal",lambda i:i in kar)) if off=="india" else (("Surrey Canada",lambda i:True),)):
            tg=next(t for t in d["targets"] if t["name"]==name); ids={i for i in every if f(i)}
            eq(f"boss {name} month",tg["mtd"],R.mtd(ids)); eq(f"boss {name} day",tg["day"],sum(1 for x in R.ret if oid(x,"Counselor_Owner") in ids and x["Date_Confirmation"]==day)); out.append(f"info boss {name} {tg}")
    for a,b in (("leads_assigned","leads_assigned"),("calls","calls_made"),("converted","converted"),("retained","retained")): eq(f"boss total {a}",d["kpis"][a],tot[b])
def filing():
    mem=set(cfg["filing"]["members"]); skip=set(cfg["filing"].get("never_count_stages") or [])
    today=datetime.now(ist).date().isoformat(); lo=(datetime.now(ist)-timedelta(days=45)).date().isoformat()
    rows=[x for x in z.coql(f"select Owner, Stage, Second_Payment2, Payment_Currency, Second_Payment_Confermation, Second_Payment_Date_Confirmation from Deals where Second_Payment_Date_Confirmation between '{lo}' and '{today}'")
          if x.get("Second_Payment_Confermation")=="Yes" and oid(x) in mem and x.get("Stage") not in skip and x.get("Payment_Currency") in FL.INR]
    amt=lambda f:round(sum(float(x.get("Second_Payment2") or 0) for x in rows if f(x)),2)
    for t,n,d in got:
        if n=="filing_email":
            u=d["user"]["id"]; nm=d["user"]["full_name"]; rd=d["report_day"]
            eq(f"{t} {nm} day",round(d["collected"],2),amt(lambda x:oid(x)==u and x["Second_Payment_Date_Confirmation"]==rd))
            p=FL.targets(cfg,u,rd)
            if p: eq(f"{t} {nm} period",round(d["mtd"],2),amt(lambda x:oid(x)==u and p["start"]<=x["Second_Payment_Date_Confirmation"]<=rd)); eq(f"{t} {nm} target",d["monthly_target"],p["target"])
            else: out.append(f"info {t} {nm}: NO target period on {rd}, daily {d['daily_target']}")
        if n=="evening_email":
            eq("evening total",round(d["total"],2),amt(lambda x:x["Second_Payment_Date_Confirmation"]==today)); eq("evening people",len(d["rows"]),sum(1 for i in mem if allu[i]["status"]=="active"))
            st=[x for x in z.coql("select Owner, Stage, Modified_Time from Deals where Stage = 'File Submitted.'") if oid(x) in mem and datetime.fromisoformat(x["Modified_Time"]).astimezone(ist).date().isoformat()==today]
            out.append(f"info evening total {d['total']} files {d['nfiles']}; deals now in File Submitted changed today {len(st)}")
def mk():
    d=next(x for t,n,x in got if n=="marketing_email"); R=Raw(cfg,z,"india",d["day"])
    for p in d["per"]:
        w=R.user(p["id"]); nm=p["name"]
        # the marketing report counts leads still open as leads (Created_By / Owner of the lead) – see AGENTS 4c
        eq(f"mk {nm} created",p["created_y"],w["leads_created"]); eq(f"mk {nm} assigned",p["assigned_y"],w["leads_assigned"]); eq(f"mk {nm} ret",p["ret_y"],w["retained"]); eq(f"mk {nm} retm",p["ret_m"],R.mtd({p["id"]}))
    eq("mk retained all",d["ret_all"],sum(1 for x in R.ret if x["Date_Confirmation"]==d["day"]))
for f in (boss,filing,mk): sec(f)
finish()
