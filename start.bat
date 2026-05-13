@echo off
setlocal

set "ROOT=%~dp0"
cd /d "%ROOT%"

echo.
echo ==========================================
echo  Distressed Property Search - Local Start
echo ==========================================
echo.

if not exist "backend\.env" (
  if exist "backend\.env.example" (
    echo Creating backend\.env from backend\.env.example
    copy /Y "backend\.env.example" "backend\.env" >nul
  )
)

if not exist "frontend\.env" (
  if exist "frontend\.env.example" (
    echo Creating frontend\.env from frontend\.env.example
    copy /Y "frontend\.env.example" "frontend\.env" >nul
  )
)

where python >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python was not found on PATH.
  echo Install Python 3.11+ or add python.exe to PATH, then run this file again.
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo ERROR: npm was not found on PATH.
  echo Install Node.js 20+ or add npm to PATH, then run this file again.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  python -m venv ".venv"
  if errorlevel 1 (
    echo.
    echo ERROR: Could not create .venv.
    echo If backend is already running, stop it and try again.
    pause
    exit /b 1
  )
)

echo Installing backend dependencies...
".venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
if errorlevel 1 (
  echo.
  echo ERROR: Backend dependency install failed.
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo Installing frontend dependencies...
  npm --prefix frontend install
  if errorlevel 1 (
    echo.
    echo ERROR: Frontend dependency install failed.
    pause
    exit /b 1
  )
)

echo.
echo Starting backend on http://localhost:8000
start "LandWatch Backend" /D "%ROOT%" cmd /k ""%ROOT%.venv\Scripts\python.exe" -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000"

echo Starting frontend on http://localhost:5173
start "LandWatch Frontend" /D "%ROOT%frontend" cmd /k "npm run dev -- --host 127.0.0.1 --port 5173"

echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo API docs: http://localhost:8000/docs
echo.
echo Close the two opened terminal windows, or press Ctrl+C inside each one, to stop the app.
echo.
pause
