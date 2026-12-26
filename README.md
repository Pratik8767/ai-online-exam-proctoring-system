# AI-Powered Online Examination & Proctoring System

A web application for conducting online exams, from building the question bank to issuing certificates. It monitors students during the exam and alerts the teacher in real time.

> **Status:** In development. The features below are planned and are being built in phases.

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

- [ ] Phase 1: Foundation, login and roles
- [ ] Phase 2: Question bank and exam creation
- [ ] Phase 3: Exam engine and results
- [ ] Phase 4: Proctoring and live monitoring
- [ ] Phase 5: AI grading, analytics and certificates
- [ ] Phase 6: Polish and demo preparation

## Setup

Setup instructions will be added when Phase 1 is complete.

## About

Developed as a final-semester major project for the Master of Computer Applications (MCA) degree.
