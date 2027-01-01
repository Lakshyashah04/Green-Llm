def record(inference_co2e_g: float, quality_check_co2e_g: float, phase_prediction_co2e_g: float) -> dict:
    total = quality_check_co2e_g + phase_prediction_co2e_g
    return {"overhead_co2e_g": total, "net_benefit_requires": f"baseline > {inference_co2e_g + total:.6f} g", "classification": "estimated"}
