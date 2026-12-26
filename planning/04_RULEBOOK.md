# Rulebook

Rules for everyone, including Claude, who writes code in this project.

## 1. Working process

1. Read `05_PROGRESS.md` and take the next step from the plan.
2. Build only that step.
3. Run the tests and try the feature in the running application.
4. Update `05_PROGRESS.md`.
5. At the end of a phase, run every "done when" check, tell the user what passed or failed, and make a git commit.
6. Wait for the user's approval before the next phase.

If the plan has to change, tell the user first. Then update the planning file and add the reason to the decision log.

## 2. Scope

- Build only what is in the plan. Put new ideas under "Future scope" in the report.
- No half-finished buttons, fake data on real pages, or placeholder features.
- Do not add a library without a clear need. Record every new one in the decision log.

## 3. Code structure

- Follow the folders and layers in `02_ARCHITECTURE.md`.
- One file has one responsibility. Consider splitting it above about 300 lines.
- One function does one job. Consider splitting it above about 40 lines.
- Do not copy logic. Move shared code to a service or a common module.
- No CSS or JavaScript inside HTML files.
- Remove unused code, debug prints and commented-out code.

## 4. Naming

| Item | Style | Example |
|---|---|---|
| Python files, functions, variables | snake_case | `exam_service.py`, `start_attempt` |
| Python classes | PascalCase | `ExamAttempt` |
| Constants | UPPER_CASE | `MAX_TRUST_SCORE` |
| JavaScript functions, variables | camelCase | `saveAnswer` |
| HTML, CSS, JavaScript files, CSS classes | kebab-case | `exam-palette.js` |
| API addresses | plural nouns | `/api/questions` |
| Database tables | plural snake_case | `exam_questions` |

## 5. Python

- Add type hints to every function.
- Use a short docstring where the purpose or rule is not obvious.
- Comments explain why, not what.
- Keep fixed values and settings in one place, not scattered in the code.
- Raise the project's own errors in services; one handler converts them to API responses.
- Never hide an error with an empty `except`.

## 6. Frontend

- Send every API call through the shared API helper.
- Show loading, empty and error states on every data page.
- Insert user text with `textContent`, never `innerHTML`.
- Use shared CSS variables for colours and spacing.
- Load all libraries from the project, never from the internet.

## 7. Security

- Check role and ownership on the server for every request. Hiding a button is not security.
- Never send correct answers, model answers or keywords to a student during an exam.
- Never trust time, marks or trust score sent by the browser.
- Keep secrets in `.env`. Never commit `.env` or the database.
- Hash passwords with bcrypt. Never log passwords or tokens.
- Use HttpOnly, SameSite cookies, and check the origin of WebSocket connections.
- Limit the size and type of uploaded files.
- Never store or upload camera images or video.
- Keep the Content Security Policy strict. It stops pages from contacting any other server.

## 8. Testing

- Every business rule needs a test, especially timer, marks, trust score and access.
- Test wrong input and wrong roles, not only the successful case.
- Tests use a separate database.
- When a bug is fixed, add a test that would have caught it.
- Browser features are checked by hand and the result is recorded in `05_PROGRESS.md`.
- Never mark a step as done if its test failed or was not run.

## 9. Git

- Small commits with a clear message, for example `Add question import from Excel`.
- Commit only working code.
- Do not push to an online repository unless the user asks.

## 10. Definition of done

A step is done when:

- [ ] It works in the running application
- [ ] Its tests pass, along with all older tests
- [ ] Wrong input shows a clear message
- [ ] Wrong roles are blocked
- [ ] The code is clean and follows this rulebook
- [ ] `05_PROGRESS.md` is updated
