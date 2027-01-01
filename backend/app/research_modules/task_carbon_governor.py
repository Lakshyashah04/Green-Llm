def can_continue(cumulative_co2e_g: float, budget_g: float | None, mandatory: bool = False) -> dict:
    allowed = mandatory or budget_g is None or cumulative_co2e_g < budget_g
    return {"allowed": allowed, "reason": "mandatory safety/quality operation" if mandatory else ("within task budget" if allowed else "optional operation would exceed task carbon budget")}
