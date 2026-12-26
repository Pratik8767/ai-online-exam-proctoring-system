# Progress

**Current phase:** All phases complete
**Next step:** Checks by the user (see "Waiting for the user"), then the report

## Phases

| Phase | Status | Finished on |
|---|---|---|
| 1. Foundation, login and roles | Complete | 2026-12-26 |
| 2. Question bank and exam creation | Complete | 2026-12-26 |
| 3. Exam engine and results | Complete | 2026-12-26 |
| 4. Proctoring and live monitoring | Complete | 2026-12-26 |
| 5. AI grading, analytics and certificates | Complete, phone scan still to be tried | 2026-12-26 |
| 6. Polish and demo preparation | Complete, checks on real devices still to be done | 2026-12-26 |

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
| 3.1 | 2026-12-26 | Automated tests and Edge browser test |
| 3.2 | 2026-12-26 | Edge browser test, all five question types |
| 3.3 | 2026-12-26 | Edge browser test with the network turned off and on |
| 3.4 | 2026-12-26 | Edge browser test: refresh, second tab, unsent answer |
| 3.5 | 2026-12-26 | Edge browser test: server submitted an expired attempt by itself |
| 3.6 | 2026-12-26 | Marks match a hand-calculated paper; parallel save and submit test |
| 3.7 | 2026-12-26 | Automated tests and Edge browser test |
| 3.8 | 2026-12-26 | Automated tests; PDF opened and checked |
| 3.9 | 2026-12-26 | 257 automated tests passed; Phase 1 and 2 browser tests repeated |
| 4.1 | 2026-12-26 | Works in Edge with no request to any other server |
| 4.2 | 2026-12-26 | Edge browser test with a simulated camera |
| 4.3 | 2026-12-26 | Simulated camera video with one, two and no faces |
| 4.4 | 2026-12-26 | Edge browser test with a real second tab; a refresh is not counted |
| 4.5 | 2026-12-26 | Automated tests: points, cooldown, minimum of 0 |
| 4.6 | 2026-12-26 | Alert reached the teacher's page in 0.2 seconds |
| 4.7 | 2026-12-26 | Automated tests and Edge browser test |
| 4.8 | 2026-12-26 | 290 automated tests passed; Phase 1 to 3 browser tests repeated |
| 5.1 | 2026-12-26 | Automated tests, including the 70/30 formula |
| 5.2 | 2026-12-26 | Edge browser test: the suggestion fills the input but is not saved |
| 5.3 | 2026-12-26 | Hand-calculated tests and Edge browser test |
| 5.4 | 2026-12-26 | Hand-calculated tests and Edge browser test |
| 5.5 | 2026-12-26 | PDF opened; its QR code was read by a scanner program |
| 5.6 | 2026-12-26 | Edge browser test without login, with valid and made-up codes |
| 5.7 | 2026-12-26 | 337 automated tests passed; Phase 1 to 4 browser tests repeated |
| 6.1 | 2026-12-26 | 5 automated tests; sample exams go through the real services |
| 6.2 | 2026-12-26 | Screenshots of the main pages checked; browser tests of Phases 1 to 5 repeated |
| 6.3 | 2026-12-26 | A test proves that every page and API has a role check; packages scanned with `pip-audit` |
| 6.4 | 2026-12-26 | Setup from the README in a fresh folder |
| 6.5 | 2026-12-26 | `start.bat` and `reset-demo.bat` run in a fresh folder |
| 6.6 | 2026-12-26 | Full demo run twice in a row with a simulated camera; the browser was blocked from the internet |
| Redesign | 2026-12-26 | 343 automated tests and all browser tests passed; text contrast of at least 4.5 and no sideways scrolling in both themes at three screen widths |

## Known issues

- `pip-audit` reports CVE-2026-137940 in Pillow 13.0.0 and no fixed version exists yet. It affects only `ImageMath`, which this project does not use.
- The rehearsal blocked the internet in the browser, not on the whole laptop. Try the demo once with Wi-Fi turned off.
- The certificate QR code was not yet scanned with a real phone.
- Face detection was tested with a simulated camera. A test with the real webcam of the demo laptop is still needed.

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
| 2026-12-26 | Results can be published early if every assigned student has submitted | No waiting for the closing time, useful in the demo |
| 2026-12-26 | Students see marks per question but not the correct answers | Questions stay reusable |
| 2026-12-26 | Added `reportlab` | Needed for PDF files |
| 2026-12-26 | MediaPipe 0.10.21 instead of the newest version | Version 1.5.0 contains code that sends usage logs to a Google server |
| 2026-12-26 | Pages may connect only to our own server (Content Security Policy) | Guarantees that camera images cannot leave the page |
| 2026-12-26 | Certificates are issued at the first download | One simple rule, also works for older results |
| 2026-12-26 | Added `scikit-learn`, `qrcode`, `pillow` and Chart.js 4.4.9 | Suggested marks, QR codes and charts |
| 2026-12-26 | Sample data is added only to a database without exams | Real data is never mixed with made-up data |
| 2026-12-26 | New look with a side menu, light and dark mode | Requested by the user. The choice is kept in the browser; without one, the computer setting is used |
| 2026-12-26 | Added the fonts Bricolage Grotesque and Figtree (open licence) | Loaded from the project, so they work offline |
| 2026-12-26 | The application opens only on this computer unless `--lan` is used | Demo passwords are public |

## Waiting for the user

- Test the webcam on the demo laptop.
- Do the demo once with Wi-Fi turned off.
- Scan a certificate QR code with a phone.
- Has the guide approved the topic?
- Does the college require MySQL?
- What is the college's report format?
