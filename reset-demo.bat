@echo off
rem Brings the demo back to its first state. Every other record is lost.
cd /d "%~dp0"
echo This deletes ALL users, questions, exams and results, then adds the sample data again.
echo Stop the application first.
set "answer="
set /p answer=Type YES to continue: 
if /i not "%answer%"=="YES" (
    echo Nothing was changed.
    exit /b 0
)
.venv\Scripts\python backend\scripts\seed.py --reset --sample
pause
