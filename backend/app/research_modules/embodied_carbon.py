def allocate(manufacturing_kg: float | None, lifetime_hours: float | None, workload_hours: float | None) -> dict:
    if not all(x is not None and x > 0 for x in [manufacturing_kg, lifetime_hours, workload_hours]):
        return {"co2e_g": None, "classification": "unavailable", "assumptions": "Missing reliable hardware lifecycle profile"}
    return {"co2e_g": manufacturing_kg * 1000 * workload_hours / lifetime_hours, "classification": "estimated", "assumptions": "Linear utilization allocation over expected lifetime"}
