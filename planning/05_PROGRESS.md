# Progress

**Current phase:** Phase 2 complete, waiting for the user's approval to start Phase 3
**Next step:** 3.1

## Phases

| Phase | Status | Finished on |
|---|---|---|
| 1. Foundation, login and roles | Complete | 2026-12-26 |
| 2. Question bank and exam creation | Complete | 2026-12-26 |
| 3. Exam engine and results | Not started | |
| 4. Proctoring and live monitoring | Not started | |
| 5. AI grading, analytics and certificates | Not started | |
| 6. Polish and demo preparation | Not started | |

## Completed steps

| Step | Date | How it was checked |
|---|---|---|
| 1.1 | 2026-12-26 | Packages installed in Python 3.12; git connected to GitHub |
| 1.2 | 2026-12-26 | Automated tests |
| 1.3 | 2026-12-26 | All 12 tables created; foreign key test |
| 1.4 | 2026-12-26 | Automated tests |
| 1.5 | 2026-12-26 | Edge browser test |
| 1.6 | 2026-12-26 | Edge browser test, all three roles |
| 1.7 | 2026-12-26 | Automated tests and Edge browser test |
| 1.8 | 2026-12-26 | 71 automated tests passed; seed script run twice |
| 2.1 | 2026-12-26 | Automated tests and Edge browser test, all five types |
| 2.2 | 2026-12-26 | Excel and CSV tests; files with errors import nothing |
| 2.3 | 2026-12-26 | Automated tests and Edge browser test |
| 2.4 | 2026-12-26 | Automated tests and Edge browser test |
| 2.5 | 2026-12-26 | Edge browser test with a teacher and a student |
| 2.6 | 2026-12-26 | 186 automated tests passed; Phase 1 browser test repeated |

## Known issues

None.

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-26 | Separate `frontend/` and `backend/` folders, one server | Clean separation, simple to run |
| 2026-12-26 | Python 3.12 | Already installed on the development laptop |
| 2026-12-26 | SQLite | Default choice, unless the college requires MySQL |
| 2026-12-26 | No Node.js or build step | Not needed, keeps setup simple |
| 2026-12-26 | One attempt per student per exam | Matches a real examination |
| 2026-12-26 | Proctoring can be turned off per exam | Backup if the camera fails in the demo |
| 2026-12-26 | Teacher decision required below a trust score of 60 | Proctoring only flags; the teacher decides |
| 2026-12-26 | A user's role cannot change after creation | Avoids a teacher's exams belonging to a student |
| 2026-12-26 | Push to GitHub when a phase is complete | Approved by the user |
| 2026-12-26 | `PROJECT_CONTEXT.md` stays out of git | It holds private planning notes and the repository is public |
| 2026-12-26 | A published exam must return to draft before editing | Students never see a half-changed exam |
| 2026-12-26 | All questions of an exam come from one subject | Matches a real paper and keeps analytics simple |
| 2026-12-26 | Added `openpyxl` and `python-multipart` | Needed for Excel files and file uploads |

## Waiting for the user

- Has the guide approved the topic?
- Does the college require MySQL?
- What is the college's report format?
