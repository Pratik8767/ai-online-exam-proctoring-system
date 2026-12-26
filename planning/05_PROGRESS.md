# Progress

**Current phase:** Phase 1 complete, waiting for the user's approval to start Phase 2
**Next step:** 2.1

## Phases

| Phase | Status | Finished on |
|---|---|---|
| 1. Foundation, login and roles | Complete | 2026-12-26 |
| 2. Question bank and exam creation | Not started | |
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

## Waiting for the user

- Has the guide approved the topic?
- Does the college require MySQL?
- What is the college's report format?
