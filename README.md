# AI-Powered Online Examination & Proctoring System

A web application for conducting online exams, from building the question bank to issuing certificates. It monitors students during the exam and alerts the teacher in real time.

> **Status:** All planned features are built (Phases 1 to 5). Sample data, final polish and demo preparation are planned (Phase 6).

## Features

**Examination**
- Separate dashboards for Admin, Teacher and Student
- Question bank with bulk upload from Excel or CSV
- MCQ, multiple-correct, true/false, numerical and descriptive questions
- Server-controlled timer, negative marking and random question order
- Auto-save, with resume after a refresh or network loss

**Proctoring**
- Detection of missing and multiple faces
- Alerts for tab switching, fullscreen exit and copy-paste
- Trust score for every attempt
- Live monitoring for teachers

**Results**
- Automatic grading of objective questions
- Suggested marks for descriptive answers, confirmed by the teacher
- Rank list, performance analytics and PDF scorecards
- PDF certificates with QR verification

## Privacy

Face detection runs in the student's browser. Camera video is never recorded or uploaded. Only the type and time of each violation are stored. Proctoring only flags activity, and the teacher makes the final decision.

## Tech Stack

| Part | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript, Jinja2, Chart.js |
| Face detection | MediaPipe |
| Live alerts | WebSockets |
| Descriptive grading | scikit-learn |
| PDF and QR | ReportLab, qrcode |
| Testing | pytest |

## Project Structure

```
backend/     API, business logic, database models and tests
frontend/    Page templates, styles and scripts
planning/    Project plan, architecture and coding rules
```

## Roadmap

- [x] Phase 1: Foundation, login and roles
- [x] Phase 2: Question bank and exam creation
- [x] Phase 3: Exam engine and results
- [x] Phase 4: Proctoring and live monitoring
- [x] Phase 5: AI grading, analytics and certificates
- [ ] Phase 6: Polish and demo preparation

## Setup

Requires Python 3.12. The commands are for Windows PowerShell, run from the project folder.

1. Create the environment and install the packages:

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

2. Create the settings file:

   ```powershell
   Copy-Item .env.example .env
   .venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Paste the printed value after `SECRET_KEY=` in `.env`.

3. Add the demo data and start the server:

   ```powershell
   .venv\Scripts\python backend\scripts\seed.py
   .venv\Scripts\python -m uvicorn app.main:app --app-dir backend
   ```

4. Open http://localhost:8000.

### Open a certificate QR code on a phone

The phone and the computer must be in the same network, for example a phone hotspot. Start the server like this:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0
```

Windows may ask to allow Python through the firewall. Other devices in the network can then open the application too, so use this only in a network you trust. Download the certificate again if the network has changed, because the QR code contains the network address.

The webcam works only on `localhost` or over HTTPS, so take exams on the computer itself.

### Demo accounts

For local use only. Change these passwords before using the system for real.

| Role | Email | Password |
|---|---|---|
| Admin | admin@example.com | Admin@123 |
| Teacher | teacher@example.com | Teacher@123 |
| Student | student@example.com | Student@123 |

### Run the tests

```powershell
.venv\Scripts\python -m pytest
```

## About

Developed as a final-semester major project for the Master of Computer Applications (MCA) degree.
