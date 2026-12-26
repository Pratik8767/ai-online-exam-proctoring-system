@echo off
rem Sets up the project on the first run, then starts it. Use "start.bat --lan" for phones.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment. This is needed only once.
    py -3.12 -m venv .venv || goto failed
)
if not exist ".venv\installed.txt" (
    echo Installing the packages. This needs the internet and is done only once.
    .venv\Scripts\python -m pip install -r requirements.txt || goto failed
    echo done> ".venv\installed.txt"
)

.venv\Scripts\python backend\scripts\start.py %*
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo The application could not start. Read the message above.
pause
exit /b 1
