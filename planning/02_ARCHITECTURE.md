# Architecture

## Main idea

Frontend and backend are separate folders that communicate through a JSON API. FastAPI also serves the pages, so there is one server, one address, and no CORS setup.

```
Browser page  →  /api/...  →  Router  →  Service  →  Model  →  Database
```

Jinja2 is used only for the page layout. Pages load their data from the API with JavaScript.

## Folder structure

```
MCA_major_project/
├── CLAUDE.md                 Session instructions
├── PROJECT_CONTEXT.md        Original scope (local only, not in git)
├── README.md
├── requirements.txt
├── .env.example
├── pytest.ini
├── .gitignore
├── planning/                 Plan, rulebook, progress
├── backend/
│   ├── app/
│   │   ├── main.py           Creates the app and connects routers
│   │   ├── core/             Settings, database, security, dependencies, errors, templates, scheduler
│   │   ├── models/           Database tables
│   │   ├── schemas/          Request and response shapes
│   │   ├── routers/          API endpoints
│   │   ├── pages/            Routes that return HTML pages
│   │   ├── services/         Business rules
│   │   └── websocket/        Live monitoring connections
│   ├── scripts/              start.py, seed.py, sample_exams.py and sample_data/
│   ├── tests/
│   └── data/                 SQLite file (not in git)
└── frontend/
    ├── templates/
    │   ├── base.html
    │   ├── auth/
    │   ├── admin/
    │   ├── teacher/
    │   ├── student/
    │   └── public/           Certificate verification
    └── static/
        ├── css/
        ├── js/
        │   ├── common/       API helper, messages, formatting
        │   ├── admin/
        │   ├── teacher/
        │   └── student/      Includes exam and proctoring modules
        ├── vendor/           Chart.js, MediaPipe, fonts
        └── models/           Face detection model
```

Create a folder only when its first file is needed.

## Backend layers

| Layer | Does | Must not |
|---|---|---|
| Router | Receives the request, checks the role, calls a service | Contain business rules or database queries |
| Service | Applies rules, reads and writes data | Know about HTTP or HTML |
| Model | Defines tables and relationships | Contain business rules |
| Schema | Validates input and shapes output | Access the database |

## API groups

| Prefix | Users | Phase |
|---|---|---|
| `/api/auth` | All | 1 |
| `/api/users` | Admin | 1 |
| `/api/subjects` | Admin edits, teacher reads | 1 |
| `/api/questions` | Teacher | 2 |
| `/api/exams` | Teacher; students list their own at `/api/exams/assigned` | 2 |
| `/api/attempts` | Student | 3 |
| `/api/reviews` | Teacher | 3 |
| `/api/results` | Teacher, student | 3 |
| `/api/monitoring` and `/ws/monitoring/{exam_id}` | Teacher | 4 |
| `/api/analytics` | All roles, own scope | 5 |
| `/api/certificates` | Student | 5 |
| `/verify` and `/verify/{code}` (pages) | Public | 5 |

## Access rules

- Only the admin creates accounts. There is no public registration.
- Teachers share the question bank but edit only their own questions.
- Teachers see and manage only their own exams.
- Students see only exams assigned to them and only their own attempts.
- The server checks ownership as well as role on every request.

## Exam flow

1. The student accepts consent and passes the camera check.
2. The server creates one attempt and stores the question order and deadline.
3. Deadline = start time + duration, or the exam closing time if that is earlier.
4. Each answer is saved at once. Typed answers are saved after a short pause in typing.
5. If the network fails, unsaved answers wait in the browser and are sent on reconnection, if time remains.
6. The clock keeps running during a refresh, network loss or power cut.
7. The student submits, or the server submits when time ends. Submitting twice has no extra effect.

## Live monitoring flow

1. The student's browser detects a violation and sends its type to the API.
2. The server checks the attempt and cooldown, sets the time, saves it and updates the trust score.
3. The server pushes the alert to the teacher over WebSocket.
4. The student's browser also sends a heartbeat every 10 seconds. After 25 seconds without one, the student is shown as offline.
5. If the teacher's page reconnects, it first reloads the current state, so no alert is lost.
