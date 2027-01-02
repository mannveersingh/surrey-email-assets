from audit_lib import *
import audit_lib
class _P(dict):
    pass
def parts(office,ts,day=None):
    if day: D.report_day=lambda *a,**k: day
    import writer
    writer.write=lambda cfg,f:{x["user_id"]:writer._fallback(x) for x in f}      # words only, no numbers
    for t in ts:
        build(t,"me" if t=="preview" else "team")
    try: check(office)
    except BaseException: out.append(traceback.format_exc()[-1500:])
    finish()
def go(office,brs):
    for t in [f"{office}_staff",f"{office}_3pm"]: build(t)
    for b in brs: build("branch_"+b)
    if office=="india": build("preview","me"); build("india_staff","me")
    try: check(office)
    except BaseException: out.append(traceback.format_exc()[-1500:])
    finish()
def check(office):
    cfg,z=base(); day=D.report_day(cfg,office); T.use_day(cfg,day); R=Raw(cfg,z,office,day); O=open_state(cfg,z,office); global PIDS; PIDS=audit_lib.PIDS
    allu={u["id"]:u for u in z.users("AllUsers")}; roles=cfg["offices"][office]["roles"]; oos=set(cfg["out_of_scope_users"])
    act={i for i,u in allu.items() if (u.get("role") or {}).get("id") in roles and i not in oos and u.get("status")=="active"}
    people=z.attendance(day)
    seen=set()
    for t,n,d in got:
        if n=="staff_email" and t==office+"_staff" and d["user_id"] not in seen:
            u=d["user_id"]; seen.add(u); nm=d["full_name"]; r=R.user(u)
            for k,v in r.items(): eq(f"staff {nm} {k}",d["kpis"][k],v)
            eq(f"staff {nm} overdue",d["kpis"]["overdue"],O["late"][u]+O["calls"][u]); eq(f"staff {nm} pending",len(d["pending"]),O["pend"][u]); explain(z,nm,u,[x["id"] for x in d["pending"]],BUILT[t])
            if d.get("progress"): eq(f"staff {nm} month",d["progress"]["my_mtd"],R.mtd({u}))
            eq(f"staff {nm} email",True,any(m["to"]==(allu[u].get("email") or "").lower() and nm in m["subject"] for m in mails))
            eq(f"staff {nm} checkedin",bool((d.get("attendance") or {}).get("first_in")),(people.get(allu[u]["email"].lower()) or {}).get("FirstIn") not in (None,"","-"))
        if n=="reminder_email":
            u=d["user_id"]; nm=d["full_name"]; c=d["counts"]
            if c["pending_leads"]<=15: explain(z,nm,u,[x["id"] for x in d["leads"]],BUILT[t])
            eq(f"3pm {nm} leads",c["pending_leads"],O["pend"][u]); eq(f"3pm {nm} tasks",c["overdue_tasks"],O["late"][u]); eq(f"3pm {nm} calls",c["overdue_calls"],O["calls"][u])
            eq(f"3pm {nm} due tasks",sum(1 for x in d["due_today"] if x["module"]=="Tasks"),O["today"][u])
        if n=="branch_email" and t.startswith("branch_") and t.split("_")[1]==d["branch"].lower().split()[0]:
            b=d["branch"]; kar=set(cfg["branches"]["karnal"])
            inb=lambda i: office=="canada" or ((i in kar)==(b=="Karnal"))
            ids={i for i in act if inb(i)}; every={i for i,u in allu.items() if (u.get("role") or {}).get("id") in roles and i not in oos and inb(i)}
            us={i:R.user(i) for i in ids}; s=lambda k:sum(x[k] for x in us.values()); t_=d["team"]
            eq(f"{b} month",d["mtd_retained"],R.mtd(every)); eq(f"{b} day",d["day_retained"],sum(1 for x in R.ret if oid(x,"Counselor_Owner") in every and x["Date_Confirmation"]==day))
            for k,k2 in (("leads_in","leads_assigned"),("calls","calls_made"),("converted","converted")): eq(f"{b} {k}",t_[k],s(k2))
            eq(f"{b} tasks done",t_["followups_done"],sum(1 for x in R.closed if oid(x) in ids and x["Status"]=="Completed")); eq(f"{b} tasks ahead",t_["followups_pending"],sum(O["ahead"][i] for i in ids))
            eq(f"{b} overdue",t_["overdue"],sum(O["late"][i]+O["calls"][i] for i in ids)); PIDS["_"]=set().union(*[PIDS[i] for i in ids]); explain(z,b,"_",[x["id"] for x in d["uncontacted"]],BUILT[t]); eq(f"{b} uncontacted",len(d["uncontacted"]),sum(O["pend"][i] for i in ids))
            eq(f"{b} missed",t_["missed_calls"],sum(1 for x in R.calls if oid(x) in ids and x["Call_Type"]=="Missed")); eq(f"{b} people",len(d["rows"]),len(ids)); eq(f"{b} target",d["target"],cfg["branch_managers"]["surrey_canada" if office=="canada" else b.lower()]["target"])
            out.append(f"info {b}: month {d['mtd_retained']}/{d['target']} day {d['day_retained']} team {t_}")
