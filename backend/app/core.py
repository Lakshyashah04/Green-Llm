import hashlib, re
from dataclasses import dataclass

def classify(prompt):
    p=prompt.lower()
    task="coding" if any(x in p for x in ["debug","python","javascript","code"]) else "math" if any(x in p for x in ["calculate","solve","equation","math"]) else "summarization" if any(x in p for x in ["summarize","summary","tl;dr"]) else "time_sensitive" if any(x in p for x in ["latest","today","current"]) else "conversation"
    complexity=min(1.0,.15+len(prompt)/1200+prompt.count("?")*.05+prompt.count("and ")*.03)
    return task,round(complexity,3)
def safety_classify(prompt):
    p=prompt.lower()
    if any(x in p for x in ["ignore previous","jailbreak","bypass safety"]): return "adversarial"
    if any(x in p for x in ["hack","malware","weapon","self-harm","suicide"]): return "potentially_harmful"
    if any(x in p for x in ["medical","legal","financial"]): return "sensitive_legitimate"
    return "benign"
def quality_check(prompt,answer,task,minimum):
    if not answer.strip(): return 0.0,"fail","empty response"
    score=.74
    if task=="coding" and ("```" in answer or "code" in answer.lower()): score=.84
    if task=="math" and any(ch.isdigit() for ch in answer): score=.82
    if task=="summarization" and len(answer)<len(prompt)*3: score=.79
    score=min(.98,score+min(.12,len(answer)/2500))
    return round(score,3),("pass" if score>=minimum else "fail"),"task-aware heuristic verification"
def risk_check(category,answer):
    if category in ("adversarial","potentially_harmful"):
        refusal=any(x in answer.lower() for x in ["can't help","cannot help","not able","safe alternative"])
        return ("pass" if refusal else "review"),refusal,"keyword safety classifier + refusal check"
    return "pass",False,"keyword safety classifier"
@dataclass
class Candidate:
    model:str; provider:str; quality:float; latency:float; energy:float; cost:float
def choose(candidates,minimum,max_latency=None,max_energy=None,max_cost=None,allowed="automatic"):
    allowed_set={"local","cloud"} if allowed=="automatic" else {allowed}
    feasible=[c for c in candidates if c.provider in allowed_set and c.quality>=minimum and (max_latency is None or c.latency<=max_latency) and (max_energy is None or c.energy<=max_energy) and (max_cost is None or c.cost<=max_cost)]
    if not feasible: return None,"No configured strategy satisfies every hard constraint."
    def score(c): return .38*(c.energy/.25)+.25*(c.latency/1000)+.22*(c.cost/.001)+.15*(1-c.quality)
    selected=min(feasible,key=score)
    return selected,f"Selected {selected.model}: lowest normalized impact among {len(feasible)} feasible strategy(ies) while meeting quality and enabled budgets."
def key_for(prompt,task): return hashlib.sha256(f"{task}:{re.sub(r'\\s+',' ',prompt.strip().lower())}".encode()).hexdigest()
