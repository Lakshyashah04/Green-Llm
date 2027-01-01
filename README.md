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

### Run the full app with Docker

With Docker Desktop running, from the repository root, start the app:

```bash
docker compose up --build -d
```

Open <http://localhost:10000>. The Compose setup builds the frontend and API into one NeuralLeaf container. To also run Ollama locally in Docker, use the `local-llm` profile (the Ollama image is large, around 2.5 GB):

```bash
docker compose --profile local-llm up --build -d
docker compose exec ollama ollama pull qwen2.5:1.5b
```

When that profile is enabled, NeuralLeaf connects to Ollama at `http://ollama:11434`; Docker's service name is used because `localhost` inside the app container points back to that container. If you want cloud providers too, create `backend/.env` from `backend/.env.example` and add your keys there before starting Compose. Keep that file private; it is excluded from the Docker build context.

Useful commands:

```bash
docker compose logs -f neuralleaf
docker compose down
```

The named `neuralleaf-data` and `ollama-data` volumes keep the database and downloaded model between container restarts. `docker compose down -v` removes those volumes and their data.

### Cloud inference

Cloud mode uses any OpenAI-compatible chat-completions endpoint. From `backend/`, copy `.env.example` to `.env`, set `OPENAI_API_KEY`, and adjust `OPENAI_BASE_URL` and `OPENAI_MODEL` if needed. Restart FastAPI after changing `.env`; secrets never go to the browser. If the provider rejects a request, GreenLLM returns the provider error instead of silently reporting a demo response.

See `docs/architecture.md`, `docs/methodology.md`, and `experiments/benchmark.py` for the implementation and research plan.
