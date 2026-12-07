# python run_hard_1207_V1.py <model> <ctx> <arm> <plain|evid> <think 0|1>
import sys, json, time, subprocess, threading, urllib.request, csv, os, re, copy
model, ctx, arm, variant, tl = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
think = tl!="0"
think_val = False if tl=="0" else (True if tl=="1" else tl)
OUT="QWEN_HARD_RESULTS_1207_V4.csv"; LOG=f"hard4_logs_1207/{arm}.jsonl"; os.makedirs("hard4_logs_1207",exist_ok=True)
tasks=[json.loads(l) for l in open("hard_set_1207_V4.jsonl")]
peak={"vram":0.0}; stop=False
def poll():
    while not stop:
        try: peak["vram"]=max(peak["vram"],float(subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True).stdout.strip())/1024)
        except Exception: pass
        time.sleep(2)
threading.Thread(target=poll,daemon=True).start()
def schema_for(t):
    s=copy.deepcopy(t["schema"])
    if variant=="cont" and t["kind"]=="doctype":
        s["properties"]={"_container_analysis":{"type":"string"},"contains_embedded_docs":{"type":"boolean"},**s["properties"]}; s["required"]=["_container_analysis","contains_embedded_docs"]+s["required"]
    elif variant in ("evid","cont"):
        s["properties"]={"_reasoning":{"type":"string"},**s["properties"]}; s["required"]=["_reasoning"]+s["required"]
    return s
def call(t):
    sch=schema_for(t); p=t["prompt"]
    if variant=="cont" and t["kind"]=="doctype": p+=" First fill _container_analysis: who produced the outermost document, its main purpose, and whether any invoice/table is only a quoted attachment; set contains_embedded_docs; then doc_type for the OUTERMOST document only."
    elif variant in ("evid","cont"): p+=" First write brief working in _reasoning (quote the exact text you rely on), then the answer fields."
    if think: p+=" After thinking, reply with ONLY the JSON object matching: "+json.dumps(sch)
    body={"model":model,"stream":True,"think":think_val,"keep_alive":"10m",
          "options":{"temperature":0,"num_ctx":ctx,"num_predict":6000 if think else 1500},
          "messages":[{"role":"user","content":p+"\n\n"+t["text"]}]}
    if not think: body["format"]=sch
    req=urllib.request.Request(""+os.environ.get("OLLAMA_URL","http://localhost:11434")+"/api/chat",json.dumps(body).encode(),{"Content-Type":"application/json"})
    t0=time.time(); ttft=None; out=""; last={}
    with urllib.request.urlopen(req,timeout=420) as r:
        for line in r:
            d=json.loads(line); m=d.get("message",{})
            if ttft is None and (m.get("content") or m.get("thinking")): ttft=time.time()-t0
            out+=m.get("content","")
            if d.get("done"): last=d
    return out,ttft,last
def parse(out):
    try: return json.loads(out)
    except Exception: pass
    m=re.findall(r"\{.*\}",out,re.S)
    for c in reversed(m):
        try: return json.loads(c)
        except Exception: continue
    return None
def score(t,j):
    if not isinstance(j,dict) or not all(k in j for k in t["schema"]["required"]): return False,False,0
    if t["kind"]=="doctype" and j["doc_type"] not in t["schema"]["properties"]["doc_type"]["enum"]: return False,False,0
    em=True; fp=0
    for k,g in t["gold"].items():
        v=j.get(k)
        if k=="flags":
            v=v if isinstance(v,list) else []; em&=(sorted(map(str,v))==g); fp=len(set(map(str,v))-set(g))
        elif isinstance(g,float): em&=isinstance(v,(int,float)) and not isinstance(v,bool) and abs(v-g)<0.01
        else: em&=(v==g)
    return True,em,fp
agg={"doctype":[0,0],"extract":[0,0],"audit":[0,0]}; sv=n=empty=trunc=fps=0; tps=[]; tt=[]; split=""
lf=open(LOG,"w")
for t in tasks:
    out,ttft,last=call(t); n+=1
    if not out.strip(): empty+=1
    if last.get("done_reason")=="length": trunc+=1
    j=parse(out); a,b,fp=score(t,j); sv+=a; fps+=fp; agg[t["kind"]][0]+=b; agg[t["kind"]][1]+=1
    if last.get("eval_duration"): tps.append(last["eval_count"]/(last["eval_duration"]/1e9))
    if ttft: tt.append(ttft)
    if not split:
        l=subprocess.run(["ollama","ps"],capture_output=True,text=True).stdout.splitlines()[1:2]; split=" ".join(l[0].split()[3:6]) if l else ""
    lf.write(json.dumps(dict(id=t["id"],ok=bool(b),schema=bool(a),gold=t["gold"],got=j,raw=out[:1500],eval_count=last.get("eval_count"),done=last.get("done_reason")))+"\n"); lf.flush()
stop=True
tot=sum(v[0] for v in agg.values())
row=dict(arm=arm,model=model,ctx=ctx,variant=variant,think=tl,n=n,schema_valid_pct=round(100*sv/n,1),exact_pct=round(100*tot/n,1),
 doctype_pct=round(100*agg["doctype"][0]/agg["doctype"][1],1),extract_pct=round(100*agg["extract"][0]/agg["extract"][1],1),audit_pct=round(100*agg["audit"][0]/agg["audit"][1],1),audit_false_pos=fps,
 tok_s=round(sorted(tps)[len(tps)//2],1) if tps else 0,ttft_s=round(sorted(tt)[len(tt)//2],2) if tt else 0,peak_vram_gb=round(peak["vram"],1),ps=split,empty=empty,truncated=trunc)
new=not os.path.exists(OUT)
with open(OUT,"a",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(row))
    if new: w.writeheader()
    w.writerow(row)
print(row)
