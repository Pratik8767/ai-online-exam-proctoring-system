"""Exam API. Teachers manage their own exams and students list their assigned ones."""

from decimal import Decimal
from typing import Any

from fastapi import APIRouter

from app.core.dependencies import DbSession, StudentUser, TeacherUser
from app.models import Attempt, Exam, ExamStatus, User
from app.schemas.exam import (
    AssignedExam,
    ExamDetail,
    ExamInput,
    ExamQuestionResponse,
    ExamQuestionsInput,
    ExamStudentsInput,
    ExamSummary,
    StudentChoice,
)
from app.services import attempt_service, exam_service, user_service

router = APIRouter(prefix="/api/exams", tags=["Exams"])


def get_common_fields(exam: Exam) -> dict[str, Any]:
    """Return the values that every exam response contains."""
    return {
        "id": exam.id,
        "title": exam.title,
        "subject_name": exam.subject.name,
        "starts_at": exam.starts_at,
        "ends_at": exam.ends_at,
        "duration_minutes": exam.duration_minutes,
        "timing": exam_service.get_timing(exam),
        "question_count": len(exam.exam_questions),
        "total_marks": sum((entry.marks for entry in exam.exam_questions), Decimal("0")),
    }


def to_summary(exam: Exam) -> ExamSummary:
    return ExamSummary(
        **get_common_fields(exam), status=exam.status, student_count=len(exam.assignments)
    )


def to_detail(exam: Exam) -> ExamDetail:
    questions = [
        ExamQuestionResponse(
            question_id=entry.question_id,
            text=entry.question.text,
            topic=entry.question.topic,
            type=entry.question.type,
            marks=entry.marks,
            negative_marks=entry.negative_marks,
        )
        for entry in exam.exam_questions
    ]
    return ExamDetail(
        **to_summary(exam).model_dump(),
        subject_id=exam.subject_id,
        instructions=exam.instructions,
        pass_percentage=exam.pass_percentage,
        proctoring_enabled=exam.proctoring_enabled,
        questions=questions,
        student_ids=[assignment.student_id for assignment in exam.assignments],
    )


def to_assigned_exam(exam: Exam, attempt: Attempt | None) -> AssignedExam:
    return AssignedExam(
        **get_common_fields(exam),
        instructions=exam.instructions,
        proctoring_enabled=exam.proctoring_enabled,
        attempt_id=attempt.id if attempt else None,
        attempt_status=attempt.status if attempt else None,
        results_published=exam.status == ExamStatus.RESULTS_PUBLISHED,
    )


@router.get("")
def list_exams(teacher: TeacherUser, db: DbSession) -> list[ExamSummary]:
    return [to_summary(exam) for exam in exam_service.list_exams(db, teacher)]


@router.post("", status_code=201)
def create_exam(data: ExamInput, teacher: TeacherUser, db: DbSession) -> ExamDetail:
    return to_detail(exam_service.create_exam(db, data, teacher))


@router.get("/assigned")
def list_assigned_exams(student: StudentUser, db: DbSession) -> list[AssignedExam]:
    """Return the logged-in student's exams, without any questions."""
    attempts = attempt_service.get_attempts_by_exam(db, student)
    return [
        to_assigned_exam(exam, attempts.get(exam.id))
        for exam in exam_service.list_assigned_exams(db, student)
    ]


@router.get("/student-choices", response_model=list[StudentChoice])
def list_student_choices(_teacher: TeacherUser, db: DbSession) -> list[User]:
    """Return the students who can be assigned."""
    return user_service.list_active_students(db)


@router.get("/{exam_id}")
def get_exam(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamDetail:
    return to_detail(exam_service.get_own_exam(db, exam_id, teacher))


@router.put("/{exam_id}")
def update_exam(
    exam_id: int, data: ExamInput, teacher: TeacherUser, db: DbSession
) -> ExamDetail:
    return to_detail(exam_service.update_exam(db, exam_id, data, teacher))


@router.delete("/{exam_id}", status_code=204)
def delete_exam(exam_id: int, teacher: TeacherUser, db: DbSession) -> None:
    exam_service.delete_exam(db, exam_id, teacher)


@router.put("/{exam_id}/questions")
def set_questions(
    exam_id: int, data: ExamQuestionsInput, teacher: TeacherUser, db: DbSession
) -> ExamDetail:
    return to_detail(exam_service.set_questions(db, exam_id, data.questions, teacher))


@router.put("/{exam_id}/students")
def set_students(
    exam_id: int, data: ExamStudentsInput, teacher: TeacherUser, db: DbSession
) -> ExamDetail:
    return to_detail(exam_service.set_students(db, exam_id, data.student_ids, teacher))


@router.post("/{exam_id}/publish")
def publish_exam(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamDetail:
    return to_detail(exam_service.publish_exam(db, exam_id, teacher))


@router.post("/{exam_id}/unpublish")
def unpublish_exam(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamDetail:
    return to_detail(exam_service.unpublish_exam(db, exam_id, teacher))
