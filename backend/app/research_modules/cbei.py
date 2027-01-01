def net_carbon_benefit(baseline_co2e_g: float, inference_co2e_g: float, overhead_co2e_g: float) -> dict:
    net = baseline_co2e_g - inference_co2e_g - overhead_co2e_g
    return {"net_savings_g": round(net, 6), "break_even": net > 0, "classification": "estimated"}
