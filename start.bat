@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [Setup] .venv non trovato, primo avvio: preparo l'ambiente con uv sync...
    echo [Setup] .venv not found, first run: setting up environment with uv sync...
    where uv >nul 2>nul
    if errorlevel 1 (
        echo.
        echo ERRORE: "uv" non e' installato o non e' nel PATH.
        echo ERROR: "uv" is not installed or not on PATH.
        echo Installa uv da: https://docs.astral.sh/uv/getting-started/installation/
        pause
        exit /b 1
    )
    uv sync
    if errorlevel 1 (
        echo.
        echo ERRORE: "uv sync" e' fallito, controlla l'output sopra.
        echo ERROR: "uv sync" failed, check the output above.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" Deimos.py
pause
