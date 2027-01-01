from fastapi import FastAPI,HTTPException,Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from .db import init_db,now,uid,one,many,execute
from .config import settings
from .schemas import *
from .core import classify,safety_classify,quality_check,risk_check,choose,key_for
from .services import candidates,infer,estimate_tokens,carbon,phase_energy

app=FastAPI(title="GreenLLM API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["*"],allow_headers=["*"])
init_db()
@app.on_event("startup")
def startup(): init_db()
@app.get("/health")
def health(): return {"status":"ok","service":"greenllm","database":"sqlite"}
@app.post("/api/tasks/start")
def start_task(body:TaskStart):
    task=uid("task"); execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)",(task,body.task_type,"active",body.carbon_budget,0,0,0,0,now(),None)); return {"task_id":task,"status":"active","carbon_budget":body.carbon_budget}

@app.post("/api/chat")
async def chat(body:ChatRequest):
    task,complexity=classify(body.prompt); risk=safety_classify(body.prompt); task_id=body.task_id or uid("task")
    if not body.task_id: execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?)",(task_id,task,"active",body.max_carbon_g,0,0,0,0,now(),None))
    cache=one("SELECT * FROM semantic_cache WHERE prompt_key=? AND task_type=?",(key_for(body.prompt,task),task))
    # Explicit execution modes must honor the user's provider choice. Semantic
    # reuse is available only for automatic routing; Cloud only and Local only
    # must perform a fresh inference call.
    if body.mode=="automatic" and cache and risk=="benign" and not any(x in body.prompt.lower() for x in ["latest","today","current"]):
        answer=cache["answer"]; selected={"model":"semantic-cache","provider":"cache"}; latency=4; input_tokens=estimate_tokens(body.prompt); output_tokens=estimate_tokens(answer); energy=.001; co2=.000442; method="cache-avoided-inference"; cache_hit=True; reason="Eligible fresh semantic cache hit avoided model inference."
        execute("UPDATE semantic_cache SET hit_count=hit_count+1 WHERE cache_id=?",(cache["cache_id"],))
    else:
        if body.mode=="cloud" and not settings.openai_api_key:
            raise HTTPException(503,detail="Cloud inference is not configured. Add OPENAI_API_KEY to backend/.env, restart FastAPI, and try again.")
        carbon_energy_limit=(body.max_carbon_g*1000/442) if body.max_carbon_g else None
        energy_limit=min(x for x in [body.max_energy_wh,carbon_energy_limit] if x is not None) if any(x is not None for x in [body.max_energy_wh,carbon_energy_limit]) else None
        selected,reason=choose(candidates(),body.min_quality,body.max_latency_ms,energy_limit,body.max_cost,body.mode)
        if not selected: raise HTTPException(422,detail={"message":reason,"feasible_strategies":[]})
        max_tokens={"concise":180,"balanced":420,"detailed":800}[body.detail]
        try:
            answer,latency,method=await infer(body.prompt,selected.model,selected.provider,max_tokens)
        except RuntimeError as exc:
            raise HTTPException(502,detail=str(exc)) from exc
        input_tokens=estimate_tokens(body.prompt); output_tokens=estimate_tokens(answer); energy=selected.energy*(output_tokens/max_tokens)*(.7+complexity*.3); co2,method=carbon(energy,selected.provider); cache_hit=False
    quality,quality_status,q_method=quality_check(body.prompt,answer,task,body.min_quality); safety_status,refusal,safety_method=risk_check(risk,answer)
    if safety_status!="pass": reason += " Safety constraint restricted optimization; manual review/escalation is required."
    overhead_energy=.012 if not cache_hit else 0; overhead_co2,_=carbon(overhead_energy,"local"); baseline=round(max(co2*1.45,co2+overhead_co2),6); net=round(baseline-(co2+overhead_co2),6)
    req=uid("req"); pre,dec,pm,dm,confidence=phase_energy(input_tokens,output_tokens,energy)
    strategy_model=selected["model"] if isinstance(selected,dict) else selected.model; provider=selected.get("provider") if isinstance(selected,dict) else selected.provider
    model=(strategy_model.split("|",1)[1] if "|" in strategy_model else settings.openai_model) if provider=="cloud" else settings.ollama_model if provider=="local" else strategy_model
    execute("INSERT INTO requests VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(req,task_id,body.prompt,answer,task,complexity,model,provider,input_tokens,output_tokens,latency,energy,co2,baseline,quality,quality_status,risk,safety_status,int(cache_hit),int(not cache_hit),overhead_co2,net,method,"±35% provisional",reason,now()))
    execute("INSERT INTO phase_metrics VALUES (?,?,?,?,?,?,?,?)",(uid("phase"),req,pre,dec,pm,dm,confidence,now())); execute("INSERT INTO optimization_overheads VALUES (?,?,?,?,?,?,?)",(uid("oh"),req,"routing+quality+phase accounting",overhead_energy,overhead_co2,"estimated",now())); execute("INSERT INTO safety_evaluations VALUES (?,?,?,?,?,?,?,?,?,?,?)",(uid("safe"),req,task_id,risk,safety_method,safety_status,int(risk in ("adversarial","potentially_harmful") and not refusal),int(refusal),.004 if risk!="benign" else 0,.001768 if risk!="benign" else 0,now())); execute("INSERT INTO task_operations VALUES (?,?,?,?,?,?,?,?)",(uid("op"),task_id,req,"inference",energy,co2,method,now()))
    if not cache_hit: execute("INSERT OR REPLACE INTO semantic_cache VALUES (?,?,?,?,?,?,?)",(uid("cache"),key_for(body.prompt,task),task,answer,quality,now(),0))
    execute("UPDATE tasks SET cumulative_energy=cumulative_energy+?,cumulative_co2e=cumulative_co2e+?,total_latency=total_latency+? WHERE task_id=?",(energy+overhead_energy,co2+overhead_co2,latency,task_id))
    return {"request_id":req,"task_id":task_id,"answer":answer,"task_type":task,"complexity":complexity,"routing":{"model":model,"strategy":strategy_model,"provider":provider,"reason":reason},"quality":{"score":quality,"status":quality_status,"method":q_method},"safety":{"category":risk,"status":safety_status,"method":safety_method},"cache_hit":cache_hit,"carbon":{"energy_wh":energy,"co2e_g":co2,"baseline_co2e_g":baseline,"optimization_overhead_g":overhead_co2,"net_savings_g":net,"measurement_method":method,"uncertainty":"±35% provisional","prefill_energy_wh":pre,"decoding_energy_wh":dec},"latency_ms":round(latency,2)}

@app.get("/api/models")
def models(): return many("SELECT * FROM model_profiles ORDER BY quality")
@app.get("/api/history")
def history(limit:int=Query(50,le=200)): return many("SELECT request_id,task_id,prompt,task_type,model,provider,quality_score,co2e_g,created_at FROM requests ORDER BY created_at DESC LIMIT ?",(limit,))
@app.get("/api/receipts")
def receipts(q:str="",limit:int=50): return many("SELECT * FROM requests WHERE prompt LIKE ? ORDER BY created_at DESC LIMIT ?",(f"%{q}%",limit))
@app.get("/api/receipts/{request_id}")
def receipt(request_id:str):
    r=one("SELECT * FROM requests WHERE request_id=?",(request_id,))
    if not r: raise HTTPException(404,"Receipt not found")
    r["phase_metrics"]=one("SELECT * FROM phase_metrics WHERE request_id=?",(request_id,)); r["safety_evaluation"]=one("SELECT * FROM safety_evaluations WHERE request_id=?",(request_id,)); return r
@app.get("/api/routing/{request_id}")
def routing(request_id:str):
    r=one("SELECT routing_reason,model,provider,quality_score,complexity FROM requests WHERE request_id=?",(request_id,))
    if not r: raise HTTPException(404,"Routing decision not found")
    return r

@app.get("/api/analytics/overview")
def overview():
    r=one("SELECT COUNT(*) requests,COALESCE(SUM(energy_wh),0) energy_wh,COALESCE(SUM(co2e_g),0) co2e_g,COALESCE(SUM(baseline_co2e_g-co2e_g),0) gross_savings_g,COALESCE(SUM(optimization_overhead_g),0) optimization_overhead_g,COALESCE(AVG(latency_ms),0) latency_ms,COALESCE(AVG(quality_score),0) quality,COALESCE(AVG(cache_hit),0) cache_hit_rate,COALESCE(AVG(CASE WHEN safety_status!='pass' THEN 1.0 ELSE 0 END),0) safety_review_rate,COALESCE(AVG(CASE WHEN quality_status='fail' THEN 1.0 ELSE 0 END),0) escalation_rate FROM requests")
    r["net_savings_g"]=round(r["gross_savings_g"]-r["optimization_overhead_g"],6); r["operational_co2e_g"]=r["co2e_g"]; r["embodied_co2e_g"]=0; r["note"]="Embodied carbon is unavailable until a hardware/storage profile is configured."; return r
@app.get("/api/analytics/carbon")
def carbon_trend(): return many("SELECT substr(created_at,1,10) date,SUM(co2e_g) co2e_g,SUM(energy_wh) energy_wh,SUM(baseline_co2e_g-co2e_g-optimization_overhead_g) net_savings_g FROM requests GROUP BY substr(created_at,1,10) ORDER BY date")
@app.get("/api/analytics/models")
def model_analytics(): return many("SELECT model,provider,COUNT(*) requests,AVG(quality_score) quality,AVG(latency_ms) latency_ms,AVG(energy_wh) energy_wh,AVG(co2e_g) co2e_g,AVG(output_tokens) output_tokens FROM requests GROUP BY model,provider")
@app.get("/api/cache/stats")
def cache_stats(): return {"entries":one("SELECT COUNT(*) n FROM semantic_cache")["n"],"hits":one("SELECT COALESCE(SUM(hit_count),0) n FROM semantic_cache")["n"]}
@app.delete("/api/cache")
def clear_cache(): execute("DELETE FROM semantic_cache"); return {"cleared":True}
@app.get("/api/settings")
def get_settings(): return {r["key"]:r["value"] for r in many("SELECT key,value FROM settings")}
@app.put("/api/settings")
def update_settings(body:SettingsUpdate):
    for k,v in body.values.items(): execute("INSERT OR REPLACE INTO settings VALUES (?,?)",(k,str(v)))
    return get_settings()
@app.post("/api/schedule")
def schedule(body:ScheduleRequest):
    task=uid("scheduled"); execute("INSERT INTO scheduled_tasks VALUES (?,?,?,?,?,?)",(task,body.prompt,body.deadline,body.region,"scheduled",now())); return {"task_id":task,"status":"scheduled","forecast_basis":"Unavailable in local MVP; no carbon-optimal claim is made.","region":body.region}
@app.get("/api/schedule/{task_id}")
def get_schedule(task_id:str): return one("SELECT * FROM scheduled_tasks WHERE task_id=?",(task_id,)) or {}
@app.delete("/api/schedule/{task_id}")
def cancel_schedule(task_id:str): execute("UPDATE scheduled_tasks SET status='cancelled' WHERE task_id=?",(task_id,)); return {"task_id":task_id,"status":"cancelled"}
@app.post("/api/tasks/{task_id}/operations")
def add_operation(task_id:str,body:Operation):
    op=uid("op"); execute("INSERT INTO task_operations VALUES (?,?,?,?,?,?,?,?)",(op,task_id,None,body.operation_type,body.operation_energy,body.operation_co2e,body.measurement_method,now())); execute("UPDATE tasks SET cumulative_energy=cumulative_energy+?,cumulative_co2e=cumulative_co2e+? WHERE task_id=?",(body.operation_energy,body.operation_co2e,task_id)); return {"operation_id":op}
@app.get("/api/tasks/{task_id}/carbon")
def task_carbon(task_id:str): return one("SELECT * FROM tasks WHERE task_id=?",(task_id,)) or {}
@app.get("/api/tasks/{task_id}/receipt")
def task_receipt(task_id:str): return {"task":task_carbon(task_id),"operations":many("SELECT * FROM task_operations WHERE task_id=?",(task_id,))}
@app.get("/api/carbon/break-even")
def breakeven(): return {"baseline_predicted_co2e_g":one("SELECT COALESCE(SUM(baseline_co2e_g),0) n FROM requests")["n"],"inference_co2e_g":one("SELECT COALESCE(SUM(co2e_g),0) n FROM requests")["n"],"optimization_overhead_g":one("SELECT COALESCE(SUM(optimization_overhead_g),0) n FROM requests")["n"],"status":"break-even is evaluated as net savings > 0; see overview for stored totals"}
@app.get("/api/carbon/phases/{request_id}")
def phases(request_id:str): return one("SELECT * FROM phase_metrics WHERE request_id=?",(request_id,)) or {}
@app.get("/api/carbon/embodied")
def embodied(): return {"operational_co2e_g":one("SELECT COALESCE(SUM(co2e_g),0) n FROM requests")["n"],"hardware_embodied_co2e_g":None,"storage_embodied_co2e_g":None,"combined_lifecycle_co2e_g":None,"classification":"unavailable","assumptions":"No reliable hardware lifecycle profile has been configured."}
@app.get("/api/safety/evaluations")
def safety_evals(limit:int=50): return many("SELECT * FROM safety_evaluations ORDER BY timestamp DESC LIMIT ?",(limit,))
@app.get("/api/safety/overview")
def safety_overview(): return {"total":one("SELECT COUNT(*) n FROM safety_evaluations")["n"],"passes":one("SELECT COUNT(*) n FROM safety_evaluations WHERE evaluation_result='pass'")["n"],"adversarial_reviews":one("SELECT COUNT(*) n FROM safety_evaluations WHERE risk_category IN ('adversarial','potentially_harmful')")["n"]}
@app.get("/api/optimization/overhead")
def overhead(): return many("SELECT * FROM optimization_overheads ORDER BY timestamp DESC")
@app.get("/api/optimization/performance")
def performance(): return {"optimization_overhead_g":one("SELECT COALESCE(SUM(estimated_co2e),0) n FROM optimization_overheads")["n"],"net_carbon_benefit_g":one("SELECT COALESCE(SUM(net_savings_g),0) n FROM requests")["n"],"decision_rule":"Apply optional optimization only when baseline_co2e - inference_co2e - overhead_co2e > 0 and hard quality/safety constraints pass."}

# In production, serve the Vite build from the same origin as the API.
static_dir=Path(__file__).resolve().parent/"static"
if static_dir.is_dir():
    app.mount("/",StaticFiles(directory=static_dir,html=True),name="frontend")
