@echo off
REM Start Task Trail and open it in the browser. Close this window to stop.
cd /d "%~dp0"
where py >nul 2>nul && (py -3 -m task_trail %*) || (python -m task_trail %*)
pause
