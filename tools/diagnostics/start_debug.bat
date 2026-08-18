@echo off
rem Same as start.bat, but turns on the verbose combat decision tracing
rem ([COND-DBG]/[MT-DBG]/[REQ-DBG]) and saves everything to combat_debug.log
rem in the repo root, so it can be reviewed after closing Deimos.
rem Use this only when you need to debug why auto-combat picked (or skipped)
rem a specific card - normal day-to-day use should stay on start.bat.
cd /d "%~dp0\..\.."

if not exist ".venv\Scripts\python.exe" (
    echo [Setup] .venv non trovato, esegui prima start.bat una volta.
    echo [Setup] .venv not found, run start.bat once first.
    pause
    exit /b 1
)

set DEIMOS_COMBAT_DEBUG=1
echo Debug combat attivo. Log completo in: combat_debug.log
echo Combat debug is ON. Full log at: combat_debug.log
".venv\Scripts\python.exe" -u Deimos.py > combat_debug.log 2>&1
pause
