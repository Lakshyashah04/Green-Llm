# NeuralLeaf

GreenLLM is a laptop-first, quality-constrained and safety-aware inference gateway. It selects a feasible local or cloud strategy, records environmental evidence, accounts for optimization overhead, and exposes the evidence through a React/Vite UI.

## Quick start

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Optional local inference uses Ollama. Without Ollama or a cloud key, a clearly labelled deterministic demo provider keeps the complete flow testable.

### Cloud inference

Cloud mode uses any OpenAI-compatible chat-completions endpoint. From `backend/`, copy `.env.example` to `.env`, set `OPENAI_API_KEY`, and adjust `OPENAI_BASE_URL` and `OPENAI_MODEL` if needed. Restart FastAPI after changing `.env`; secrets never go to the browser. If the provider rejects a request, GreenLLM returns the provider error instead of silently reporting a demo response.

See `docs/architecture.md`, `docs/methodology.md`, and `experiments/benchmark.py` for the implementation and research plan.
