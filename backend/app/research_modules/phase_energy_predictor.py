def predict(input_tokens: int, output_tokens: int, total_energy_wh: float) -> dict:
    share = max(.25, min(.55, input_tokens / max(input_tokens + output_tokens, 1)))
    return {"prefill_energy_wh": total_energy_wh * share, "decoding_energy_wh": total_energy_wh * (1-share), "method": "estimated-phase-model", "confidence": "medium"}
