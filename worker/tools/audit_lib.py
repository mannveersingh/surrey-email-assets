"""One-off accuracy audit (branch only). Builds the real emails WITHOUT sending or saving anything, then recounts the numbers
from org-wide raw Zoho rows with separate code. READ-ONLY. Output encrypted in the public log."""
import os, sys, json, subprocess, base64, gzip, collections, traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,"..","src"))
import run as RUN, state as S, send_now as SN, data as D, zoho, marketing as MK, filing_head as FH, filing as FL, filing_engine as FE, marketing_engine as ME, targets as T
import email_engine as EE, email_engine_extra as EX
mails, got, out = [], [], []
cur=[None]; BUILT={}
zoho.Zoho.send=lambda self,to,subject,html,cc=None: mails.append({"t":cur[0],"to":to,"cc":cc,"subject":subject,"html":html}) or "audit"
def nosave(*a,**k): raise RuntimeError("audit: a save was attempted")
S.save=nosave; S.mark_sent=nosave; RUN.log_to_dashboard=lambda *a,**k:None; MK.save_to_dashboard=lambda d:None
def cap(mod,name,pick=lambda a,k:a[0]):
    f=getattr(mod,name)
    def g(*a,**k):
        got.append((cur[0],name,pick(a,k))); return f(*a,**k)
    setattr(mod,name,g)
cap(EE,"staff_email"); cap(EE,"boss_email"); cap(EX,"branch_email"); cap(EX,"reminder_email"); cap(FE,"filing_email"); cap(ME,"marketing_email")
cap(FH,"evening_email",lambda a,k:{"rows":a[1],"total":a[2],"nfiles":a[3]}); cap(FH,"head_email",lambda a,k:{"data":a[1],"un":a[2]})
def build(t,to="team"):
    cur[0]=t; n=len(mails); BUILT[t]=datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds")
    try: SN.execute({"template":t,"to":to},lambda **k:None); out.append(f"[build] {t}: {len(mails)-n} emails")
    except BaseException as e: out.append(f"[build] {t}: ERROR {type(e).__name__} {e}\n"+traceback.format_exc()[-900:])
res=collections.Counter()
def eq(what,a,b):
    ok=a==b; res["ok" if ok else "diff"]+=1
    if not ok: out.append(f"DIFF {what}: email={a} zoho={b}")
def oid(x,k="Owner"): return (x.get(k) or {}).get("id")
class Raw:
    """org-wide rows for one local day, no owner filter, counted in Python"""
    def __init__(s,cfg,z,office,day):
        s.cfg,s.z,s.office,s.day=cfg,z,office,day; s.tz=ZoneInfo(cfg["offices"][office]["tz"])
        d=datetime.strptime(day,"%Y-%m-%d"); a=d.replace(tzinfo=s.tz); b=a+timedelta(hours=23,minutes=59,seconds=59); f=lambda t:t.isoformat(timespec="seconds")
        W=f"between '{f(a)}' and '{f(b)}'"; q=z.coql
        s.leads=q(f"select Owner, Created_By, Created_Time from Leads where Created_Time {W}")+q(f"select Owner, Created_By, Created_Time from Leads where (Converted__s = true and Created_Time {W})")
        s.leads=list({x["id"]:x for x in s.leads}.values())
        s.notes=q(f"select Created_By from Notes where Created_Time {W}")
        s.calls=q(f"select Owner, Call_Type, Call_Duration, Outgoing_Call_Status, What_Id from Calls where Call_Start_Time {W}")
        s.ccalls=q(f"select Created_By, Call_Duration, Call_Start_Time, Created_Time, Outgoing_Call_Status from Calls where Created_Time {W}")
        s.tasks=q(f"select Created_By from Tasks where Created_Time {W}")
        s.closed=q(f"select Owner, Status from Tasks where Closed_Time {W}")
        s.dealsn=q(f"select Created_By from Deals where Created_Time {W}")
        m0=day[:8]+"01"
        s.ret=q(f"select Counselor_Owner, Date_Confirmation, Initial_Payment_Confirmation from Deals where Date_Confirmation between '{m0}' and '{day}'")
        s.ret=[x for x in s.ret if x.get("Initial_Payment_Confirmation")=="Yes"]
    def user(s,u):
        c=lambda rows,k:sum(1 for x in rows if oid(x,k)==u)
        made=sum(1 for x in s.calls if oid(x)==u and x.get("Call_Duration") and x["Call_Type"]!="Missed" and x.get("Outgoing_Call_Status")!="Cancelled")
        sch=sum(1 for x in s.ccalls if oid(x,"Created_By")==u and not x.get("Call_Duration") and x.get("Call_Start_Time") and x.get("Outgoing_Call_Status")!="Cancelled" and datetime.fromisoformat(x["Call_Start_Time"])>datetime.fromisoformat(x["Created_Time"]))
        return {"leads_assigned":c(s.leads,"Owner"),"leads_created":c(s.leads,"Created_By"),"notes":c(s.notes,"Created_By"),"calls_made":made,"calls_scheduled":sch,
                "tasks_created":c(s.tasks,"Created_By"),"converted":c(s.dealsn,"Created_By"),"retained":sum(1 for x in s.ret if oid(x,"Counselor_Owner")==u and x["Date_Confirmation"]==s.day)}
    def mtd(s,ids): return sum(1 for x in s.ret if oid(x,"Counselor_Owner") in ids)
def open_state(cfg,z,office):
    """pending leads + overdue work, org-wide rows, runbook 3 + 4a"""
    tz=ZoneInfo(cfg["offices"][office]["tz"]); today=datetime.now(tz).date().isoformat(); ws="2026-11-20"; now=datetime.now(tz)
    start=datetime(2026,11,20,tzinfo=tz); f=lambda t:t.isoformat(timespec="seconds")
    touched=set(); leads=[]; t=start
    while t<now:
        e=min(t+timedelta(days=7),now+timedelta(minutes=1)); W=f"between '{f(t)}' and '{f(e-timedelta(seconds=1))}'"
        leads+=z.coql(f"select Owner, Created_Time from Leads where Created_Time {W}")
        touched|={oid(x,"What_Id") for x in z.coql(f"select What_Id, Outgoing_Call_Status from Calls where Created_Time {W}") if x.get("Outgoing_Call_Status")!="Cancelled"}
        touched|={oid(x,"Parent_Id") for x in z.coql(f"select Parent_Id from Notes where Created_Time {W}")}
        t=e
    rd=[x for x in z.coql("select Contact_Name, Initial_Payment_Confirmation from Deals where Initial_Payment_Confirmation = 'Yes'")]
    skip={x["id"] for x in rd}|{oid(x,"Contact_Name") for x in rd}
    rid={x["id"] for x in rd}
    skip|={x["id"] for x in z.coql(f"select Converted_Deal from Leads where (Converted__s = true and Converted_Date_Time >= '{f(now-timedelta(days=90))}')") if oid(x,"Converted_Deal") in rid}
    global PIDS; PIDS=collections.defaultdict(set)
    for x in leads:
        if x["id"] not in touched and x["id"] not in skip: PIDS[oid(x)].add(x["id"])
    pend=collections.Counter(oid(x) for x in leads if x["id"] not in touched and x["id"] not in skip)
    reema=cfg["reema_user_id"]
    ts=[x for x in z.coql(f"select Owner, Due_Date, Status, What_Id, Who_Id from Tasks where Due_Date >= '{ws}'") if x.get("Status")!="Completed"]
    cs=z.coql("select Owner, What_Id, Who_Id, Call_Start_Time from Calls where Outgoing_Call_Status = 'Overdue'")
    w={oid(x,"What_Id") for x in ts+cs}-{None}
    rl={x["id"] for x in z.coql_in("select Owner from Leads where id in ({ids})",list(w)) if oid(x)==reema}
    keep=lambda x: oid(x,"What_Id") not in skip and oid(x,"Who_Id") not in skip and oid(x,"What_Id") not in rl
    ts=[x for x in ts if keep(x)]; cs=[x for x in cs if keep(x)]
    return {"pend":pend,"late":collections.Counter(oid(x) for x in ts if x["Due_Date"]<today),"ahead":collections.Counter(oid(x) for x in ts if x["Due_Date"]>=today),
            "today":collections.Counter(oid(x) for x in ts if x["Due_Date"]==today),"calls":collections.Counter(oid(x) for x in cs)}
def explain(z,nm,u,mine,t0):
    import requests
    for i in sorted(set(mine)^PIDS[u]):
        r=z.record("Leads",i) or {}
        q=lambda m,k:[x["Created_Time"] for x in z.coql(f"select Created_Time from {m} where {k} = '{i}'")]
        out.append(f"  lead {i} {'only in email' if i in mine else 'only in recount'} email built {t0}: created {r.get('Created_Time')} modified {r.get('Modified_Time')} owner ok {((r.get('Owner') or {}).get('id'))==u} converted {r.get('$converted')} calls {q('Calls','What_Id')} notes {q('Notes','Parent_Id')}")
def finish():
    out.insert(0,f"RESULT checks ok={res['ok']} different={res['diff']} emails={len(mails)}")
    raw=json.dumps({"out":out,"mails":mails},default=str).encode()
    enc=subprocess.run(["openssl","cms","-encrypt","-aes256","-binary","-outform","DER",os.path.join(H,"audit_cert.pem")],input=gzip.compress(raw),capture_output=True,check=True).stdout
    print(f"checks ok={res['ok']} different={res['diff']}"); print("ENC-BEGIN"); print(base64.encodebytes(enc).decode()); print("ENC-END")
def base():
    cfg=RUN.cfg_load(); T.load(cfg); return cfg, zoho.Zoho(cfg)
