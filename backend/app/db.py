import sqlite3, uuid
from datetime import datetime, timezone
from .config import settings

def now(): return datetime.now(timezone.utc).isoformat()
SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (request_id TEXT PRIMARY KEY, task_id TEXT, prompt TEXT, answer TEXT, task_type TEXT, complexity REAL, model TEXT, provider TEXT, input_tokens INTEGER, output_tokens INTEGER, latency_ms REAL, energy_wh REAL, co2e_g REAL, baseline_co2e_g REAL, quality_score REAL, quality_status TEXT, safety_category TEXT, safety_status TEXT, cache_hit INTEGER, optimization_applied INTEGER, optimization_overhead_g REAL, net_savings_g REAL, measurement_method TEXT, uncertainty TEXT, routing_reason TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS tasks (task_id TEXT PRIMARY KEY, task_type TEXT, task_status TEXT, carbon_budget REAL, cumulative_energy REAL DEFAULT 0, cumulative_co2e REAL DEFAULT 0, total_latency REAL DEFAULT 0, total_cost REAL DEFAULT 0, created_at TEXT, completed_at TEXT);
CREATE TABLE IF NOT EXISTS task_operations (operation_id TEXT PRIMARY KEY, task_id TEXT, request_id TEXT, operation_type TEXT, operation_energy REAL, operation_co2e REAL, measurement_method TEXT, timestamp TEXT);
CREATE TABLE IF NOT EXISTS phase_metrics (phase_id TEXT PRIMARY KEY, request_id TEXT, prefill_energy REAL, decoding_energy REAL, prefill_method TEXT, decoding_method TEXT, confidence TEXT, timestamp TEXT);
CREATE TABLE IF NOT EXISTS optimization_overheads (overhead_id TEXT PRIMARY KEY, request_id TEXT, operation_type TEXT, estimated_energy REAL, estimated_co2e REAL, actual_or_estimated TEXT, timestamp TEXT);
CREATE TABLE IF NOT EXISTS safety_evaluations (evaluation_id TEXT PRIMARY KEY, request_id TEXT, task_id TEXT, risk_category TEXT, verification_method TEXT, evaluation_result TEXT, attack_success INTEGER, refusal_correctness INTEGER, additional_energy REAL, additional_co2e REAL, timestamp TEXT);
CREATE TABLE IF NOT EXISTS semantic_cache (cache_id TEXT PRIMARY KEY, prompt_key TEXT UNIQUE, task_type TEXT, answer TEXT, quality_score REAL, created_at TEXT, hit_count INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS scheduled_tasks (task_id TEXT PRIMARY KEY, prompt TEXT, deadline TEXT, region TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS model_profiles (model TEXT PRIMARY KEY, provider TEXT, quality REAL, latency_ms REAL, energy_wh REAL, cost REAL, sample_size INTEGER, measurement_method TEXT);
CREATE TABLE IF NOT EXISTS embodied_carbon_profiles (profile_id TEXT PRIMARY KEY, hardware_type TEXT, hardware_model TEXT, manufacturing_footprint REAL, expected_lifetime REAL, data_source TEXT, confidence TEXT);
"""
def conn():
    c=sqlite3.connect(settings.database_url); c.row_factory=sqlite3.Row; return c
def init_db():
    c=conn(); c.executescript(SCHEMA)
    c.executemany("INSERT OR IGNORE INTO model_profiles VALUES (?,?,?,?,?,?,?,?)",[("demo-local","local",.72,900,.18,0,0,"estimated"),("ollama-local","local",.78,850,.22,0,0,"estimated"),("cloud-compatible","cloud",.90,650,.08,.0002,0,"estimated")]); c.commit(); c.close()
def one(sql,args=()):
    c=conn(); r=c.execute(sql,args).fetchone(); c.close(); return dict(r) if r else None
def many(sql,args=()):
    c=conn(); r=[dict(x) for x in c.execute(sql,args).fetchall()]; c.close(); return r
def execute(sql,args=()):
    c=conn(); value=c.execute(sql,args).lastrowid; c.commit(); c.close(); return value
def uid(prefix): return f"{prefix}_{uuid.uuid4().hex[:12]}"
