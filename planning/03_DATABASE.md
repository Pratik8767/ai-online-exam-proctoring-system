# Database Design

SQLite through SQLAlchemy, portable to MySQL. Every table has an `id` primary key.

## Tables

| Table | Main columns |
|---|---|
| `users` | full_name, email (unique), password_hash, role, is_active, created_at |
| `subjects` | name (unique), code (unique), is_active |
| `questions` | subject_id, created_by, topic, difficulty, type, text, numeric_answer, numeric_tolerance, model_answer, keywords, is_active |
| `options` | question_id, text, is_correct, position |
| `exams` | title, subject_id, created_by, instructions, starts_at, ends_at, duration_minutes, pass_percentage, proctoring_enabled, status, results_published_at |
| `exam_questions` | exam_id, question_id, marks, negative_marks |
| `exam_assignments` | exam_id, student_id, assigned_at |
| `attempts` | exam_id, student_id, consent_at, started_at, deadline_at, submitted_at, status, question_order, session_token, last_seen_at, trust_score, review_decision, review_note |
| `answers` | attempt_id, question_id, selected_option_ids, numeric_value, text_answer, is_marked_for_review, saved_at, suggested_marks, awarded_marks |
| `violations` | attempt_id, type, points_deducted, occurred_at |
| `results` | attempt_id (unique), score, max_score, percentage, is_passed, rank |
| `certificates` | result_id (unique), code (unique), issued_at |

## Unique pairs

- `exam_questions`: exam + question
- `exam_assignments`: exam + student
- `attempts`: exam + student (one attempt per exam)
- `answers`: attempt + question

## Fixed values

| Field | Values |
|---|---|
| role | admin, teacher, student |
| question type | single_choice, multiple_choice, true_false, numerical, descriptive |
| difficulty | easy, medium, hard |
| exam status | draft, published, results_published |
| attempt status | in_progress, submitted, auto_submitted |
| violation type | tab_switch, fullscreen_exit, multiple_faces, face_missing, copy_paste |
| review decision | pending, cleared, disqualified |

"Upcoming", "live" and "ended" are calculated from the exam times and are not stored.

## Data rules

- Store all times in UTC. Show them in the user's local time.
- Store marks as decimal values, not floating point.
- Turn on foreign key checks in SQLite; they are off by default.
- Deactivate users, subjects and used questions instead of deleting them.
- `question_order` and `selected_option_ids` are JSON columns.
- Schema changes during development: recreate the database and run the seed script.

## Exam editing rules

- Settings and questions can change only while the exam is a draft.
- A published exam can move back to draft until the first student starts it.
- Students can be added to a published exam until it closes. A student who has started cannot be removed.
- Once an exam uses a question, the question's subject and type are fixed. After an attempt starts, the question is locked.
- All questions of an exam belong to the exam's subject.

## Marking rules

| Case | Marks |
|---|---|
| Correct | Full marks |
| Wrong | Minus the question's negative marks |
| Not answered | 0 |
| Multiple-correct | Full marks only for the exact set; anything else is wrong |
| Numerical | Correct if within the tolerance |
| Descriptive | Set by the teacher, from 0 to full marks; no negative marks |

- A total score may be negative. The percentage is never shown below 0.
- Equal scores share a rank: 1, 1, 3.
- Absent students are listed as absent and get no rank.

## Suggested marks

- Suggestion = 70% text similarity + 30% keyword match, rounded to the nearest half mark.
- Without keywords, only the text similarity counts.
- The suggestion is stored separately and never counts until the teacher saves marks.

## Analytics rules

- A topic is weak below 50% of its marks.
- Real question difficulty: easy from 70%, medium from 40%, hard below 40% of the marks on average.
- Disqualified attempts are left out. Student and admin averages use published results only.

## Trust score rules

Every attempt starts at 100.

| Violation | Deduction |
|---|---|
| Tab switch | 10 |
| Fullscreen exit | 10 |
| Multiple faces | 15 |
| Face missing for 5+ seconds | 5 |
| Copy-paste | 5 |

In addition:

- The score never goes below 0.
- The same violation type within 10 seconds counts once.
- One continuous "face missing" or "multiple faces" incident counts once.
- Multiple faces must be visible for 2 seconds before counting.
- A camera that is turned off counts as face missing.
- The proctoring switch of an exam controls only the camera checks. Tab switch, fullscreen and copy-paste are always checked.
- The trust score never changes marks by itself.

## Publishing results

Results can be published only when:

1. No attempt is in progress, and either the exam window has ended or every assigned student has submitted.
2. Every answered descriptive question has final marks.
3. Every attempt with a trust score below 60 has a teacher decision.

A disqualification needs a written reason. Publishing calculates ranks. Marks are locked afterwards. A student who passed gets the certificate at the first download. Disqualified students get no rank and no certificate.
