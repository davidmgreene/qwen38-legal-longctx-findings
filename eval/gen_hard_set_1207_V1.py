# 30 harder synthetic tasks (doc-type classify, extraction w/ distractors+nulls, audit flags). Invented text only.
import json, random, hashlib, copy
random.seed(1207)
def money(x): return f"${x:,.2f}"
names=["Alder Co","Birch LLC","Cedar Inc","Dune Partners","Elm Group","Fir Holdings","Gale Corp","Hazel Ltd"]
tasks=[]
# A: doc type (10)
DT={"type":"object","required":["doc_type"],"properties":{"doc_type":{"type":"string","enum":["invoice","letter","order","statement","notice","other"]}}}
hdr={"invoice":"INVOICE No. {n}","letter":"Dear Mr. {p},","order":"ORDER OF THE COURT (synthetic)","statement":"ACCOUNT STATEMENT, period ending {d}","notice":"NOTICE OF MEETING","other":"Cookie recipe card"}
dist=["As discussed in our prior letter,","See the attached invoice for details.","Refer to the earlier order.","Your statement is available online.","This is not a notice of default."]
order=["invoice","letter","order","statement","notice","other","invoice","statement","letter","other"]
for i,t in enumerate(order):
    body=hdr[t].format(n=random.randint(100,999),p=random.choice(names),d="2026-03-31")+"\n"+" ".join(random.sample(dist,2))+"\nRegarding payment of "+money(random.randint(10,90)*100)+" due next month."
    tasks.append(dict(id=f"DT{i+1:02d}",kind="doctype",schema=DT,prompt="Classify the document by what it IS (its header), not by documents it mentions. Use 'other' if none fits.",text=body,gold={"doc_type":t}))
# B: extraction (10)
EX={"type":"object","required":["issue_date","total_due","payer","payee","reference"],"properties":{"issue_date":{"type":"string"},"total_due":{"type":"number"},"payer":{"type":"string"},"payee":{"type":"string"},"reference":{"type":["string","null"]}}}
mon=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
for i in range(10):
    y,m,d=2026,random.randint(1,12),random.randint(1,28)
    fmt=i%3
    ds=[f"{m:02d}/{d:02d}/{y}",f"{d} {mon[m-1]} {y}",f"{mon[m-1]} {d}, {y}"][fmt]
    sub=random.randint(10,90)*50.0; tax=round(sub*0.07,2); prior=random.randint(1,9)*100.0; tot=round(sub+tax,2)
    pa,pe=random.sample(names,2); ref=None if i%4==3 else f"REF-{random.randint(1000,9999)}"
    txt=f"Date issued: {ds} (US date format)\nBill to (payer): {pa}\nPay to (payee): {pe}\n"+(f"Reference: {ref}\n" if ref else "")+f"Subtotal {money(sub)}\nTax {money(tax)}\nPrior balance (already paid, ignore): {money(prior)}\nTOTAL DUE THIS INVOICE: {money(tot)}\n(Synthetic.)"
    tasks.append(dict(id=f"EX{i+1:02d}",kind="extract",schema=EX,prompt="Extract the fields. issue_date as YYYY-MM-DD. reference is null if absent. total_due excludes prior balance.",text=txt,gold=dict(issue_date=f"{y}-{m:02d}-{d:02d}",total_due=tot,payer=pa,payee=pe,reference=ref)))
# C: audit flags (10)
AU={"type":"object","required":["flags"],"properties":{"flags":{"type":"array","items":{"type":"string"}}}}
for i in range(10):
    rows=[]; used=set()
    clean=i in (2,5,8)
    for k in range(8):
        due=f"2026-03-{random.randint(10,25):02d}"; paid_day=int(due[-2:])-random.randint(0,5) if clean or random.random()<.7 else int(due[-2:])+random.randint(1,6)
        amt=random.randint(5,45)*100.0
        while (amt) in used: amt=random.randint(5,45)*100.0
        used.add(amt)
        if not clean and random.random()<.12: amt=random.randint(51,90)*100.0
        rows.append([f"L{k+1:02d}",f"2026-03-{random.randint(1,9):02d}",random.choice(names),amt,due,f"2026-03-{paid_day:02d}"])
    if not clean and i%2==0: rows[5][2],rows[5][3],rows[5][1]=rows[1][2],rows[1][3],rows[1][1]
    gold=[]
    for r in rows:
        late=r[5]>r[4]; big=r[3]>5000
        dup=sum(1 for q in rows if (q[1],q[2],q[3])==(r[1],r[2],r[3]))>1
        if late or big or dup: gold.append(r[0])
    txt="Ledger (id | invoice date | vendor | amount | due | paid):\n"+"\n".join(f"{r[0]} | {r[1]} | {r[2]} | {money(r[3])} | {r[4]} | {r[5]}" for r in rows)
    tasks.append(dict(id=f"AU{i+1:02d}",kind="audit",schema=AU,prompt="Flag ledger line ids that (a) were paid after the due date, (b) have amount over $5,000.00, or (c) duplicate another line's invoice date + vendor + amount (flag both). Return ids only; empty list if none.",text=txt,gold={"flags":sorted(gold)}))
with open("hard_set_1207_V1.jsonl","w") as f:
    for t in tasks: f.write(json.dumps(t)+"\n")
print(len(tasks),sum(1 for t in tasks if t["kind"]=="audit" and not t["gold"]["flags"]),"empty-gold audits",hashlib.sha256(open("hard_set_1207_V1.jsonl","rb").read()).hexdigest()[:16])
