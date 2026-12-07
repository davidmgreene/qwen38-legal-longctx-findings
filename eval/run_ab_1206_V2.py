# Usage: python run_ab_1206_V1.py <ollama_model> <num_ctx> <arm_label> ; appends row to results CSV (new V1 file).
import sys, json, time, subprocess, threading, urllib.request, csv, os, random
model, ctx, arm = sys.argv[1], int(sys.argv[2]), sys.argv[3]
OUT = "QWEN4_AB_RESULTS_1206_V2_envarm.csv"
tasks = [json.loads(l) for l in open("eval_set_1206_V1.jsonl")]
random.seed(7)
pad = "\n".join(f"filler line {i}: routine synthetic note, no data." for i in range(40 if ctx<=8192 else 120))
runs = [(t, t["text"], False) for t in tasks]
for t in random.sample(tasks, 6): runs.append((t, pad + "\n---\n" + t["text"], True))
peak = {"vram": 0.0, "ram": 0.0}; stop = False
def poll():
    while not stop:
        try:
            v = subprocess.run(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],capture_output=True,text=True).stdout.strip()
            peak["vram"] = max(peak["vram"], float(v)/1024)
            r = subprocess.run(["powershell","-NoProfile","-Command","(Get-Process ollama* -ErrorAction SilentlyContinue | Measure WorkingSet64 -Sum).Sum/1GB"],capture_output=True,text=True).stdout.strip()
            peak["ram"] = max(peak["ram"], float(r or 0))
        except Exception: pass
        time.sleep(1.5)
threading.Thread(target=poll, daemon=True).start()
def call(t, text):
    body = {"model":model,"stream":True,"think":False,"keep_alive":"10m","format":t["schema"],
            "options":{"temperature":0,"num_ctx":ctx,"num_predict":1500},
            "messages":[{"role":"user","content":t["prompt"]+"\n\n"+text}]}
    req = urllib.request.Request(""+os.environ.get("OLLAMA_URL","http://localhost:11434")+"/api/chat", json.dumps(body).encode(), {"Content-Type":"application/json"})
    t0=time.time(); ttft=None; out=""; last={}
    with urllib.request.urlopen(req, timeout=1800) as r:
        for line in r:
            d=json.loads(line)
            if ttft is None and (d.get("message",{}).get("content") or d.get("message",{}).get("thinking")): ttft=time.time()-t0
            out+=d.get("message",{}).get("content","")
            if d.get("done"): last=d
    return out, ttft, last
def score(t, out):
    try: j=json.loads(out)
    except Exception: return False, False
    ok = all(k in j for k in t["schema"]["required"])
    if not ok: return False, False
    if t["kind"]=="classify" and j["category"] not in t["schema"]["properties"]["category"]["enum"]: return False, False
    em=True
    for k,g in t["gold"].items():
        v=j.get(k)
        if isinstance(g,(int,float)): em &= isinstance(v,(int,float)) and not isinstance(v,bool) and abs(v-g)<0.01
        else: em &= (v==g)
    return True, em
psplit=""
sv=em=n=trunc=empty=0; tps=[]; ttfts=[]
for t,text,padded in runs:
    out,ttft,last=call(t,text); n+=1
    if not psplit: psplit=subprocess.run(["ollama","ps"],capture_output=True,text=True).stdout.splitlines()[1:2]; psplit=(" ".join(psplit[0].split()[3:6]) if psplit else "")
    if not out.strip(): empty+=1
    if last.get("done_reason")=="length": trunc+=1
    a,b=score(t,out); sv+=a; em+=b
    if last.get("eval_duration"): tps.append(last["eval_count"]/(last["eval_duration"]/1e9))
    if ttft: ttfts.append(ttft)
stop=True
row=dict(arm=arm,model=model,num_ctx=ctx,n=n,schema_valid_pct=round(100*sv/n,1),exact_match_pct=round(100*em/n,1),
  tokens_per_s=round(sorted(tps)[len(tps)//2],1) if tps else 0,ttft_s_median=round(sorted(ttfts)[len(ttfts)//2],2) if ttfts else 0,
  peak_vram_gb=round(peak["vram"],1),peak_ollama_ram_gb=round(peak["ram"],1),truncated=trunc,empty=empty,ps_processor=psplit,env_fa=os.environ.get("OLLAMA_FLASH_ATTENTION","(User:"+os.popen("powershell -NoProfile -Command \"[Environment]::GetEnvironmentVariable('OLLAMA_FLASH_ATTENTION','User')\"").read().strip()+")"),env_kv=os.popen("powershell -NoProfile -Command \"[Environment]::GetEnvironmentVariable('OLLAMA_KV_CACHE_TYPE','User')\"").read().strip())
new=not os.path.exists(OUT)
with open(OUT,"a",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(row)); 
    if new: w.writeheader()
    w.writerow(row)
print(row)
