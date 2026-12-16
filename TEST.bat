@echo off
cd /d "%~dp0"
docker compose run --rm backend python manage.py test core.tests --verbosity 2
pause
