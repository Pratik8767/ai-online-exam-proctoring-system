# Master Plan

Six phases, built in order. Each phase leaves a working application. Progress is tracked in `05_PROGRESS.md`.

## Phase 1: Foundation, login and roles

| Step | Work |
|---|---|
| 1.1 | Folder structure, virtual environment (Python 3.12), pinned `requirements.txt`, `.env.example`, `.gitignore`, local git repository |
| 1.2 | Settings, database connection, common error handling |
| 1.3 | All 12 database models, so the schema changes little later |
| 1.4 | Password hashing, JWT cookie, login, logout, role checks |
| 1.5 | Base page layout, shared CSS, shared JavaScript API helper, login page |
| 1.6 | Three dashboards |
| 1.7 | Admin: add, edit and deactivate users; manage subjects |
| 1.8 | Seed script with demo accounts; tests for login and role access |

**Done when**
- Each role logs in and lands on its own dashboard.
- A wrong role is blocked on both the page and the API.
- A deactivated user is blocked at once, even with an old cookie.
- All tests pass.

## Phase 2: Question bank and exam creation

| Step | Work |
|---|---|
| 2.1 | Question add, edit, delete and filter for all five types |
| 2.2 | Excel/CSV template download, upload, row-by-row error report |
| 2.3 | Exam creation: time window, duration, pass percentage, proctoring on/off |
| 2.4 | Add questions to an exam with marks and negative marks |
| 2.5 | Assign students, then publish the exam |
| 2.6 | Tests for question validation, import and exam rules |

**Done when**
- A valid file imports completely. A file with errors imports nothing and lists each bad row.
- An assigned student sees the exam; an unassigned student does not.
- An exam with no questions or no students cannot be published.

## Phase 3: Exam engine and results

| Step | Work |
|---|---|
| 3.1 | Consent page and exam start: create the attempt, random question order and deadline |
| 3.2 | Exam screen: questions, palette, mark for review, timer |
| 3.3 | Auto-save with a retry queue for network loss |
| 3.4 | Resume after refresh or power cut |
| 3.5 | Submit, and automatic submit when time ends |
| 3.6 | Auto-grading for the four objective types |
| 3.7 | Manual marks for descriptive answers |
| 3.8 | Publish results, rank list, PDF scorecard |
| 3.9 | Tests for timer, resume, grading, ranking and answer safety |

**Done when**
- After a refresh, the same questions, order, answers and remaining time come back.
- With the browser closed, the server still submits the attempt when time ends.
- Marks match a hand-calculated example for every question type.
- No API response during the exam contains a correct answer.

## Phase 4: Proctoring and live monitoring

| Step | Work |
|---|---|
| 4.1 | Store MediaPipe and the face model inside the project |
| 4.2 | Camera check page |
| 4.3 | Face missing and multiple face detection in the browser |
| 4.4 | Tab switch, fullscreen exit and copy-paste detection |
| 4.5 | Violation API and trust score |
| 4.6 | Teacher's live monitoring page over WebSocket |
| 4.7 | Violation report per attempt, with the teacher's decision; add the decision rules to publishing and ranking |
| 4.8 | Tests for trust score, cooldown and WebSocket access |

**Done when**
- A tab switch appears on the teacher's screen within about two seconds.
- A page refresh is not counted as a violation.
- Face detection works with the internet turned off.
- Nothing from the camera is sent to the server.

## Phase 5: AI grading, analytics and certificates

| Step | Work |
|---|---|
| 5.1 | Suggested marks: 70% text similarity + 30% keyword match |
| 5.2 | Teacher review screen shows the suggestion beside the answer |
| 5.3 | Student analytics: weak topics, score trend |
| 5.4 | Teacher and admin analytics: question difficulty, overall reports |
| 5.5 | PDF certificate with a QR code |
| 5.6 | Public certificate verification page |
| 5.7 | Tests for suggestions, analytics and verification |

**Done when**
- Suggested marks never become final without the teacher.
- Scanning the QR code with a phone on the same network shows a valid certificate.
- A made-up certificate code shows "not valid".

## Phase 6: Polish and demo preparation

| Step | Work |
|---|---|
| 6.1 | Realistic sample data: subjects, questions, past attempts for the charts |
| 6.2 | UI polish: one design, empty states, clear error messages |
| 6.3 | Full security and role-access check |
| 6.4 | README with setup steps and demo accounts |
| 6.5 | Demo script and one-command start |
| 6.6 | Complete rehearsal with the internet turned off |

**Done when**
- The project sets up from the README in a fresh folder.
- The full demo runs twice in a row without an error.

## Problems prevented in advance

| Risk | Decision |
|---|---|
| Refresh gives extra time | The deadline is stored in the database when the exam starts |
| Student closes the browser and never submits | A server task regularly submits expired attempts |
| Same exam open in two tabs | The latest tab takes over; the older tab is locked |
| A refresh is counted as a tab switch | The alert is sent after a short delay, so an unloading page sends nothing |
| One incident counted many times | The server applies a cooldown per violation type |
| Fullscreen cannot return by itself after a refresh | A "Resume exam" button restores it |
| Questions change after an exam starts | Questions and exam settings lock at the first attempt |
| Windows serves JavaScript or WASM with the wrong file type | File types are set in the application itself |
| `localhost` in a QR code does not open on a phone | The QR uses the laptop's network address, found automatically; `.env` can set another one |
| College Wi-Fi blocks phone-to-laptop access | Use a phone hotspot; the code can also be typed on the verification page |
| `passlib` clashes with newer `bcrypt` versions | Use `bcrypt` directly |
| SQLite and MySQL behave differently | Use only portable SQLAlchemy features |

## Known limitations (for the report)

- Face detection can be wrong in poor light, so it only flags.
- A browser cannot detect a second device or a person helping off-camera.
- Text similarity compares words, not full meaning, so a correct answer in different words may get a low suggestion.
- PDFs support English text only.
- Live monitoring runs on one server process.
- Repeated wrong logins are not limited. A public installation would need this.
