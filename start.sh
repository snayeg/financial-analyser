#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Finance Dashboard — single-click launcher
# Usage: ./start.sh
# ─────────────────────────────────────────────────────────────────────────────
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

# ── Colors ────────────────────────────────────────────────────────────────────
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
CYAN="\033[0;36m"
RESET="\033[0m"

echo -e "${CYAN}▮ FINTERM — Personal Finance Dashboard${RESET}"
echo "─────────────────────────────────────────"

# ── 1. Python virtual-environment ─────────────────────────────────────────────
if [ ! -d "$BACKEND/.venv" ]; then
  echo -e "${YELLOW}Setting up Python virtual environment…${RESET}"
  python3 -m venv "$BACKEND/.venv"
  source "$BACKEND/.venv/bin/activate"
  pip install --quiet --upgrade pip
  pip install --quiet -r "$BACKEND/requirements.txt"
  echo -e "${GREEN}✓ Python dependencies installed${RESET}"
else
  source "$BACKEND/.venv/bin/activate"
fi

# ── 2. Node dependencies ──────────────────────────────────────────────────────
if [ ! -d "$FRONTEND/node_modules" ]; then
  echo -e "${YELLOW}Installing Node dependencies…${RESET}"
  cd "$FRONTEND"
  npm install --silent
  echo -e "${GREEN}✓ Node dependencies installed${RESET}"
fi

# ── 3. Start backend ──────────────────────────────────────────────────────────
# Load .env if present
if [ -f "$BACKEND/.env" ]; then
  set -a
  source "$BACKEND/.env"
  set +a
fi

echo -e "${GREEN}▶ Starting backend  → http://localhost:8000${RESET}"
cd "$BACKEND"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to be ready
echo -n "  Waiting for API"
for i in $(seq 1 20); do
  sleep 0.5
  if curl -s http://localhost:8000/api/health >/dev/null 2>&1; then
    echo -e " ${GREEN}✓${RESET}"
    break
  fi
  echo -n "."
done

# ── 4. Start frontend ─────────────────────────────────────────────────────────
echo -e "${GREEN}▶ Starting frontend → http://localhost:5173${RESET}"
cd "$FRONTEND"
npm run dev &
FRONTEND_PID=$!

echo ""
echo -e "${CYAN}Dashboard: http://localhost:5173${RESET}"
echo -e "${CYAN}API docs:  http://localhost:8000/docs${RESET}"
echo ""
echo "Press Ctrl+C to stop both servers."

# ── 5. Cleanup on exit ────────────────────────────────────────────────────────
trap "echo ''; echo 'Stopping…'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
wait
