@echo off
REM ─────────────────────────────────────────────────────────────────────────────
REM Finance Dashboard — Windows single-click launcher
REM ─────────────────────────────────────────────────────────────────────────────

SET ROOT=%~dp0
SET BACKEND=%ROOT%backend
SET FRONTEND=%ROOT%frontend

echo [FINTERM] Personal Finance Dashboard
echo ─────────────────────────────────────

REM ── Python virtual-environment ─────────────────────────────────────────────
IF NOT EXIST "%BACKEND%\.venv" (
    echo Setting up Python virtual environment...
    python -m venv "%BACKEND%\.venv"
    call "%BACKEND%\.venv\Scripts\activate.bat"
    pip install --quiet --upgrade pip
    pip install --quiet -r "%BACKEND%\requirements.txt"
    echo Python dependencies installed.
) ELSE (
    call "%BACKEND%\.venv\Scripts\activate.bat"
)

REM ── Node dependencies ──────────────────────────────────────────────────────
IF NOT EXIST "%FRONTEND%\node_modules" (
    echo Installing Node dependencies...
    cd /d "%FRONTEND%"
    npm install --silent
    echo Node dependencies installed.
)

REM ── Start backend in new window ─────────────────────────────────────────────
echo Starting backend on http://localhost:8000 ...
start "Finance Backend" cmd /k "cd /d "%BACKEND%" && call .venv\Scripts\activate.bat && uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM ── Start frontend in new window ────────────────────────────────────────────
echo Starting frontend on http://localhost:5173 ...
start "Finance Frontend" cmd /k "cd /d "%FRONTEND%" && npm run dev"

echo.
echo Dashboard: http://localhost:5173
echo API docs:  http://localhost:8000/docs
echo.
echo Close the terminal windows to stop the servers.
pause
