@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\reflex.exe" (
  echo Virtual environment missing or broken. Run:
  echo   python -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)

REM Free stale listeners so ports match rxconfig (UI 3847 / API 3848).
for %%P in (3847 3848) do (
  for /f "tokens=5" %%A in ('netstat -ano ^| findstr ":%%P " ^| findstr LISTENING') do (
    taskkill /F /PID %%A >nul 2>&1
  )
)

REM Load .env into process env, then start Reflex (no batch ^ line-continuations in PowerShell).
start "" powershell.exe -NoExit -ExecutionPolicy Bypass -File "%~dp0Start_Reflex.ps1"

timeout /t 12 /nobreak >nul
start "" "http://localhost:3847/login"
