#!/bin/zsh
set -e
ROOT="${0:A:h}"
cd "$ROOT"

if ! command -v python3 >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  echo "NeuralLeaf needs Python 3 and Node.js/npm. Install them, then run this file again."
  read -k 1 "?Press any key to close..."
  exit 1
fi

if [[ ! -d "$ROOT/backend/.venv" ]]; then
  python3 -m venv "$ROOT/backend/.venv"
fi
"$ROOT/backend/.venv/bin/python" -m pip install -q -r "$ROOT/backend/requirements.txt"
if [[ ! -d "$ROOT/frontend/node_modules" ]]; then (cd "$ROOT/frontend" && npm install); fi

OLLAMA_PID=""
if command -v ollama >/dev/null 2>&1; then
  if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    ollama serve >/tmp/neuralleaf-ollama.log 2>&1 &
    OLLAMA_PID=$!
    for i in {1..30}; do
      if curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then break; fi
      sleep 1
    done
  fi
  OLLAMA_MODEL="$(sed -n 's/^OLLAMA_MODEL=//p' "$ROOT/backend/.env" 2>/dev/null | tail -n 1)"
  OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:1.5b}"
  if ! ollama list 2>/dev/null | awk 'NR>1 {print $1}' | grep -Fxq "$OLLAMA_MODEL"; then
    echo "Downloading local model $OLLAMA_MODEL (first run only; this may take a few minutes)…"
    ollama pull "$OLLAMA_MODEL"
  fi
else
  echo "Ollama is not installed. Local only needs Ollama; cloud modes can still run."
fi

if ! curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1; then
  (cd "$ROOT/backend" && "$ROOT/backend/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
  BACKEND_PID=$!
else BACKEND_PID=""
fi
(cd "$ROOT/frontend" && npm run dev -- --host 127.0.0.1) &
FRONTEND_PID=$!
trap '[[ -n "$BACKEND_PID" ]] && kill "$BACKEND_PID" 2>/dev/null || true; kill "$FRONTEND_PID" 2>/dev/null || true' EXIT INT TERM
for i in {1..40}; do
  if curl -fsS http://127.0.0.1:5173 >/dev/null 2>&1; then break; fi
  sleep 1
done
open http://localhost:5173
echo "NeuralLeaf is running at http://localhost:5173. Keep this window open; press Ctrl+C to stop."
wait
