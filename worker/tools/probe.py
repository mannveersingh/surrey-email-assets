"""One-off READ-ONLY probe (branch only). Output encrypted in the public log."""
import os, sys, json, subprocess, base64, collections
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,"..","src"))
import yaml, data as D; from zoho import Zoho
cfg=yaml.safe_load(open(os.path.join(H,"..","config","settings.yaml"))); z=Zoho(cfg); out=[]
def t(name,q,n=3):
    try:
        r=z.coql(q); out.append(f"## {name}: {len(r)} rows"); out.extend(json.dumps(x) for x in r[:n]); return r
    except Exception as e: out.append(f"## {name}: ERROR {e}"); return []
for off in ("india","canada"):
    us=D.staff(z,cfg,off); own=",".join(f"'{u['id']}'" for u in us); tz=cfg["offices"][off]["tz"]; day=D.report_day(cfg,off)
    a,b=D.day_window(tz,day); wk=D.iso(a-timedelta(days=7)); A,B=D.iso(a),D.iso(b)
    out.append(f"#### {off} day {day} staff {len(us)}")
    m=t("missed 7d",f"select Call_Start_Time, Call_Type, Call_Duration, Outgoing_Call_Status, What_Id, Who_Id, Owner, Created_Time from Calls where ((Owner in ({own}) and Call_Type = 'Missed') and Call_Start_Time between '{wk}' and '{B}')",6)
    out.append(f"linked what {sum(1 for x in m if x.get('What_Id'))} who {sum(1 for x in m if x.get('Who_Id'))}")
    t("tasks done",f"select Subject, Closed_Time, Status, Owner from Tasks where ((Owner in ({own}) and Status = 'Completed') and Closed_Time between '{wk}' and '{B}')")
    f=t("open tasks future",f"select Subject, Due_Date, Status, Owner from Tasks where ((Owner in ({own}) and Due_Date >= '{day}') and Status not in ('Completed'))",5)
    out.append(str(collections.Counter(x.get("Status") for x in f)))
    c=t("scheduled calls ahead",f"select Call_Start_Time, Call_Type, Call_Duration, Outgoing_Call_Status, What_Id, Owner from Calls where (Owner in ({own}) and Call_Start_Time between '{A}' and '{D.iso(b+timedelta(days=5))}')",3)
    out.append(str(collections.Counter((x.get("Call_Type"),x.get("Outgoing_Call_Status"),bool(x.get("Call_Duration"))) for x in c)))
    t("events 30d",f"select Event_Title, Start_DateTime, Owner from Events where (Owner in ({own}) and Start_DateTime between '{D.iso(a-timedelta(days=30))}' and '{D.iso(b+timedelta(days=30))}')")
enc=subprocess.run(["openssl","cms","-encrypt","-aes256","-binary","-outform","DER",os.path.join(H,"audit_cert.pem")],input="\n".join(out).encode(),capture_output=True,check=True).stdout
print("ENC-BEGIN"); print(base64.encodebytes(enc).decode()); print("ENC-END")
