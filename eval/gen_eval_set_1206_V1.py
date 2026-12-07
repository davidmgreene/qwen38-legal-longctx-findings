# Synthetic eval set generator, seed fixed. No client text, no cites, no quotes, no court text.
import json, random, hashlib
random.seed(1206)
vendors=["Alder Roofing","Birch Plumbing","Cedar HVAC","Dune Electric","Elm Paving","Fir Drywall","Gale Glazing","Hazel Paint"]
trades=["roofing","plumbing","hvac","electrical","paving","drywall","glazing","painting"]
tasks=[]
# A. extraction (8): synthetic work-order text -> JSON schema
EX={"type":"object","required":["vendor","invoice_no","date","total","line_items"],"properties":{"vendor":{"type":"string"},"invoice_no":{"type":"string"},"date":{"type":"string"},"total":{"type":"number"},"line_items":{"type":"integer"}}}
for i in range(8):
    n=random.randint(2,6); items=[(random.choice(["labor","sealant","fasteners","permit fee","haul-away","primer","gasket"]),random.randint(2,40)*5.0) for _ in range(n)]
    v=vendors[i]; no=f"INV-{random.randint(1000,9999)}"; d=f"2026-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
    tot=sum(p for _,p in items)
    txt=f"{v} - Invoice {no}\nDate: {d}\n"+"\n".join(f"- {a}: ${p:,.2f}" for a,p in items)+f"\nTOTAL DUE: ${tot:,.2f}\n(Synthetic test document.)"
    tasks.append(dict(id=f"EX{i+1:02d}",kind="extract",schema=EX,prompt="Extract the fields. line_items = count of line item rows. Return JSON only.",text=txt,gold=dict(vendor=v,invoice_no=no,date=d,total=tot,line_items=n)))
# B. classification (8): ticket -> category enum
CL={"type":"object","required":["category"],"properties":{"category":{"type":"string","enum":["leak","electrical","structural","cosmetic","noise","pest"]}}}
bank={"leak":["Water drips from the ceiling after rain.","The under-sink pipe is soaking the cabinet floor."],"electrical":["Outlets in the hallway spark when used.","Breaker trips whenever the dryer starts."],"structural":["A diagonal crack is widening above the door frame.","The balcony railing wobbles under light pressure."],"cosmetic":["Paint is peeling in the entry closet.","Grout color is uneven in the bathroom."],"noise":["A loud banging comes from the vent at night.","The elevator hums loudly near unit 4."],"pest":["Ants are trailing along the kitchen counter.","Droppings found behind the pantry shelves."]}
cats=list(bank)
for i in range(8):
    c=cats[i%6] if i<6 else cats[(i*5)%6]; t=random.choice(bank[c])
    tasks.append(dict(id=f"CL{i+1:02d}",kind="classify",schema=CL,prompt="Classify the maintenance ticket into exactly one category. JSON only.",text="Ticket: "+t+" (Synthetic.)",gold=dict(category=c)))
# C. summarization (8): synthetic log -> JSON with 3 checkable facts
SM={"type":"object","required":["summary","busiest_day","most_common_trade","total_hours"],"properties":{"summary":{"type":"string"},"busiest_day":{"type":"string"},"most_common_trade":{"type":"string"},"total_hours":{"type":"number"}}}
days=["Mon","Tue","Wed","Thu","Fri"]
for i in range(8):
    rows=[(random.choice(days),random.choice(trades[:5]),random.randint(1,8)) for _ in range(random.randint(10,16))]
    hrs={d:0 for d in days}
    for d,_,h in rows: hrs[d]+=h
    mx=max(hrs.values())
    if list(hrs.values()).count(mx)>1: rows.append(("Wed","roofing",12)); hrs["Wed"]+=12
    mx=max(hrs.values()); bd=[d for d in days if hrs[d]==mx]
    if len(bd)>1: rows.append((bd[0],"roofing",20)); hrs[bd[0]]+=20; bd=[bd[0]]
    cnt={}
    for _,t,_ in rows: cnt[t]=cnt.get(t,0)+1
    m=max(cnt.values()); mc=[t for t in cnt if cnt[t]==m]
    if len(mc)>1: rows.append(("Mon",mc[0],1)); hrs["Mon"]+=1; cnt[mc[0]]+=1; mc=[mc[0]]
    bd=[d for d in days if hrs[d]==max(hrs.values())]
    if len(bd)>1: rows.append((bd[0],mc[0],1)); hrs[bd[0]]+=1; cnt[mc[0]]+=1; bd=[bd[0]]
    txt="Crew log (synthetic):\n"+"\n".join(f"{d} | {t} | {h}h" for d,t,h in rows)
    tasks.append(dict(id=f"SM{i+1:02d}",kind="summarize",schema=SM,prompt="Summarize in one sentence, and report busiest_day (day with most total hours), most_common_trade (most log rows), total_hours. JSON only.",text=txt,gold=dict(busiest_day=bd[0],most_common_trade=max(cnt,key=cnt.get),total_hours=float(sum(h for _,_,h in rows)))))
with open("eval_set_1206_V1.jsonl","w") as f:
    for t in tasks: f.write(json.dumps(t)+"\n")
print(len(tasks), hashlib.sha256(open("eval_set_1206_V1.jsonl","rb").read()).hexdigest()[:16])
