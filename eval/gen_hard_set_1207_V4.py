# Harder synthetic set V2: noisy headers, computed totals, cross-line audit rules. Invented text only.
import json, random, hashlib, datetime as dt
random.seed(0xCEB)
def money(x): return f"${x:,.2f}"
names=["Alder Co","Birch LLC","Cedar Inc","Dune Partners","Elm Group","Fir Holdings","Gale Corp","Hazel Ltd","Ivy Works","Juno Supply"]
mon=["January","February","March","April","May","June","July","August","September","October","November","December"]
tasks=[]
# A doc type (10): messy/ambiguous
DT={"type":"object","required":["doc_type"],"properties":{"doc_type":{"type":"string","enum":["invoice","letter","order","statement","notice","other"]}}}
fax="*** FAX TRANSMISSION  p.1/3  2026-02-11 08:14 ***\n"
def noisy(s): return s.replace("O","0",1).replace("l","1",1)
cases=[
 ("letter", "From: {a}\nSubject: FWD: INVOICE {n}\n\nPlease see below and let me know your thoughts.\n\n---- Forwarded ----\nINVOICE No. {n}\nTotal due {m}\n"),
 ("invoice", fax+"{a}\nINVOICE {n}  (second page of a multi-page packet)\nDescription ........ Amount\nWork performed ..... {m}\nTotal due: {m}\nSee also our notice of 2026-01-04."),
 ("statement", "{a}\nSTATEMENT OF ACCOUNT\nInvoice {n}   {m}\nPayments received   ({m2})\nBalance forward   {m3}\nThis is not an invoice."),
 ("notice", "NOTICE\nTo all tenants: water service will be off 9am-1pm on March 3. Questions: call {a}. No payment is due.\n"),
 ("order", "IN THE CIRCUIT COURT (synthetic)\nORDER\nThe motion is granted. Payment of {m} shall be made within 30 days to {a}.\nDONE AND ORDERED."),
 ("other", "Lunch menu - {a} Cafe\nSoup {m2}\nSandwich {m2}\nTOTAL (for a party of two) {m}\nThank you!"),
 ("letter", "{a}\nRe: Account {n}\nDear Sir or Madam:\nEnclosed is a copy of the statement and the order for your records. Payment of {m} remains outstanding.\nSincerely,\nA. Clerk"),
 ("statement", noisy("{a}\nACC0UNT STATEMENT - period ending 2026-04-30\nOpening balance {m2}\nCharges {m}\nClosing balance {m3}")),
 ("notice", "NOTICE OF INTENT TO ENTER (synthetic)\nThe landlord will enter unit 4 on March 9 for inspection. Rent invoice {n} for {m} is unaffected."),
 ("invoice", "TAX INVOICE\n{a}\nInvoice {n}\nCredit terms: net 30. Amount payable {m}.\nPlease remit with a copy of this statement."),
]
cases+=[
 ("notice","NOTICE OF HEARING (synthetic)\nA hearing is set for April 2 at 10:00. Reference your account {n}; the invoice for {m} is attached for convenience."),
 ("letter","Hi team,\nPasting the statement below for reference. No action needed today.\n\nACCOUNT STATEMENT\nBalance {m3}\n\nThanks,\n{a}"),
 ("order","PURCHASE ORDER {n}\nBuyer: {a}\nQty 40 units, total {m}. Deliver by May 1."),
 ("other","Meeting minutes (internal)\nDiscussed vendor {a}, invoice {n} and budget {m}. Action items: none."),
 ("statement","{a} - Monthly Statement\nDate range: March 1 - March 31\nPrevious balance {m2}\nNew charges {m}\nAmount now due {m3}\n(Not an invoice.)"),
 ("invoice","{a}\nINVOICE {n}\nPage 1 of 2\nLabor {m2}\nMaterials {m3}\nAmount due {m}\nPayment terms: due on receipt."),
]
for i in range(20):
    t,tpl=cases[i%len(cases)]
    a=random.choice(names); n=f"{random.randint(1000,9999)}"; m=random.randint(10,90)*100.0
    txt=tpl.format(a=a,n=n,m=money(m),m2=money(m/4),m3=money(m*0.75))
    tasks.append(dict(id=f"ND{i+1:02d}",kind="doctype",schema=DT,prompt="Classify the document by what it IS overall (the top-level document), not by documents it quotes or mentions. Use 'other' if none fits.",text=txt,gold={"doc_type":t}))
# B computed extraction (10)
EX={"type":"object","required":["due_date","net_total","payer","payee","past_due_as_of_2026-06-30"],"properties":{"due_date":{"type":"string"},"net_total":{"type":"number"},"payer":{"type":"string"},"payee":{"type":"string"},"past_due_as_of_2026-06-30":{"type":"boolean"}}}
for i in range(20):
    y=2026; im=random.randint(2,6); idd=random.randint(1,25); term=random.choice([15,30,45])
    issue=dt.date(y,im,idd); due=issue+dt.timedelta(days=term)
    k=random.randint(3,5); items=[(random.choice(["labor","materials","permit","haul-away","inspection"]),random.randint(2,40)*25.0) for _ in range(k)]
    disc=random.choice([0,0.05,0.10]); sub=sum(p for _,p in items); credit=random.choice([0,150.0,300.0])
    taxrate=random.choice([0.0,0.06,0.07]); taxable=sub*(1-disc)
    tax=round(taxable*taxrate,2); net=round(taxable+tax-credit,2)
    pa,pe=random.sample(names,2)
    lines="\n".join(f"  {a}: {money(p)}" for a,p in items)
    txt=(f"Invoice from (seller): {pe}\nBill to (buyer): {pa}\nIssued {mon[im-1]} {idd}, {y}. Terms: net {term} days from issue date.\nItems:\n{lines}\n"
         +(f"Early-pay discount of {int(disc*100)}% applies to the items subtotal (applied before tax).\n" if disc else "No discount.\n")
         +(f"Sales tax {taxrate*100:.0f}% on the discounted items subtotal.\n" if taxrate else "Tax exempt.\n")
         +(f"Less: credit memo {money(credit)} (applied after tax).\n" if credit else "")+"(No total is printed; compute it.)")
    tasks.append(dict(id=f"NE{i+1:02d}",kind="extract",schema=EX,prompt="due_date = issue date + terms, as YYYY-MM-DD. net_total = amount payable after discount, tax and credit. payer is who pays. past_due_as_of_2026-06-30 = true if due_date is before 2026-06-30.",text=txt,
        gold={"due_date":due.isoformat(),"net_total":net,"payer":pa,"payee":pe,"past_due_as_of_2026-06-30":due<dt.date(2026,6,30)}))
# C audit (10): cross-line rules
AU={"type":"object","required":["flags"],"properties":{"flags":{"type":"array","items":{"type":"string"}}}}
for i in range(20):
    clean=i in (1,4,7,12,15)
    rows=[]
    for k in range(12):
        day=dt.date(2026,3,random.randint(2,27))
        while day.weekday()>=5: day+=dt.timedelta(days=1)
        paid=day+dt.timedelta(days=random.randint(1,9))
        while paid.weekday()>=5: paid+=dt.timedelta(days=1)
        rows.append([f"L{k+1:02d}",f"INV-{100+k}",day.isoformat(),random.choice(names[:6]),random.randint(2,18)*100.0,paid])
    if not clean:
        if i%3==0: rows[3][5]=dt.date(2026,3,14)   # Saturday paid
        if i%2==1: rows[7][1]=rows[2][1]            # duplicate invoice number, other vendor
        if i%4==2:
            v=rows[0][3]
            for r in rows[:4]: r[3]=v; r[4]=2400.0   # same vendor > 8000? 4*2400=9600
    # rules: (a) paid on Sat/Sun, (b) invoice number appears more than once, (c) vendor total > 8000 (flag all lines of that vendor)
    tot={}
    for r in rows: tot[r[3]]=tot.get(r[3],0)+r[4]
    cnt={}
    for r in rows: cnt[r[1]]=cnt.get(r[1],0)+1
    gold=sorted({r[0] for r in rows if r[5].weekday()>=5 or cnt[r[1]]>1 or tot[r[3]]>8000})
    txt="Ledger (id | invoice no | invoice date | vendor | amount | paid date):\n"+"\n".join(f"{r[0]} | {r[1]} | {r[2]} | {r[3]} | {money(r[4])} | {r[5].isoformat()}" for r in rows)
    tasks.append(dict(id=f"NA{i+1:02d}",kind="audit",schema=AU,prompt="Flag every line id that (a) has a paid date falling on a Saturday or Sunday, (b) shares its invoice number with another line, or (c) belongs to a vendor whose total amount across ALL lines exceeds $8,000.00 (flag all of that vendor's lines). Return ids only; empty list if none.",text=txt,gold={"flags":gold}))
with open("hard_set_1207_V4_new60.jsonl","w") as f:
    for t in tasks: f.write(json.dumps(t)+"\n")
print(len(tasks),[len(t["gold"]["flags"]) for t in tasks if t["kind"]=="audit"],hashlib.sha256(open("hard_set_1207_V4_new60.jsonl","rb").read()).hexdigest()[:16])
