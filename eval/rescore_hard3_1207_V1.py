import json,glob,os,csv
rows=[]
for f in sorted(glob.glob("hard3_logs_1207/*.jsonl")):
    r=[json.loads(l) for l in open(f)]
    if len(r)<30: continue
    k={"DT":[0,0],"EX":[0,0],"AU":[0,0]}; core=0; swap=0; fp=0
    for d in r:
        t=d["id"][:2]; k[t][1]+=1; k[t][0]+=d["ok"]
        if t=="EX":
            g,j=d["gold"],d["got"] or {}
            c=all(j.get(x)==g[x] if not isinstance(g[x],float) else isinstance(j.get(x),(int,float)) and abs(j[x]-g[x])<.01 for x in ("due_date","net_total","past_due_as_of_2026-06-30"))
            core+=c; swap+= (j.get("payer")==g["payee"] and j.get("payee")==g["payer"])
        if t=="AU" and d["got"]: fp+=len(set(map(str,d["got"].get("flags",[])))-set(d["gold"]["flags"]))
    tot=sum(v[0] for v in k.values())
    rows.append(dict(arm=os.path.basename(f)[:-6],exact_all30=round(100*tot/30,1),doctype=k["DT"][0]*10,extract_strict=k["EX"][0]*10,extract_core_ignoring_payer_swap=core*10,payer_payee_swaps=swap,audit=k["AU"][0]*10,audit_false_pos=fp))
with open("QWEN_HARD_RESULTS_1207_V3_rescored.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
