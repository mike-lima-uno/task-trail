@echo off
REM ----------------------------------------------------------------------
REM Start Task Trail and open it in the browser. Close this window to stop.
REM   start.bat                 your tasks, JSON files in data\json
REM   start.bat --sqlite        your tasks, SQLite in data\sqlite
REM   start.bat --test          demo data (sample\json), port 8766
REM   start.bat --test --sqlite demo data as SQLite (sample\sqlite)
REM   start.bat --test --reset  demo data back to the original
REM ----------------------------------------------------------------------
cd /d "%~dp0"
where py >nul 2>nul && (py -3 -m task_trail %*) || (python -m task_trail %*)
pause
