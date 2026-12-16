@echo off
cd /d "%~dp0"
docker compose up --build -d
if errorlevel 1 (
  echo Docker build failed. Check Docker Desktop and send the error.
  pause
  exit /b 1
)
start "" http://localhost:8081
echo If loading, wait for backend startup and refresh the browser.
pause
