# GreenLLM Architecture

The request pipeline is: classify → safety classify → cache eligibility → candidate filtering → normalized Green Budget Engine decision → provider inference → quality and safety verification → phase-aware energy estimate → overhead and net-benefit calculation → SQLite receipt.

Eleven research modules are represented as independently testable concerns: Green Budget Engine, response optimizer/token budget, quality guardian, carbon receipt, semantic cache, Time Machine scheduler, carbon debt/rebound analytics, transparent adaptive-router extension point, Carbon-Break-Even Intelligence, embodied carbon service, and Safety-Efficiency Guardian.

`request_id` traces one request, while `task_id` aggregates inference, verification, escalation and other operations. Operational carbon is kept separate from embodied carbon. Provisional estimates carry a method and uncertainty rather than being presented as measurements.
