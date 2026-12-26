"""Question bank API, for teachers only."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response, UploadFile

from app.core.dependencies import DbSession, TeacherUser
from app.models import Difficulty, Question, QuestionType
from app.schemas.question import ImportReport, QuestionInput, QuestionPage, QuestionResponse
from app.services import question_file_service, question_import_service, question_service
from app.services.question_service import QuestionFilter
from app.services.subject_service import list_subjects

router = APIRouter(prefix="/api/questions", tags=["Questions"])

EXCEL_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("", response_model=QuestionPage)
def list_questions(
    teacher: TeacherUser,
    db: DbSession,
    subject_id: int | None = None,
    difficulty: Difficulty | None = None,
    type: QuestionType | None = None,
    only_mine: bool = False,
    search: str = "",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict[str, object]:
    filters = QuestionFilter(
        subject_id=subject_id,
        difficulty=difficulty,
        type=type,
        created_by=teacher.id if only_mine else None,
        search=search,
    )
    questions, total = question_service.list_questions(db, filters, page, page_size)
    return {"items": questions, "total": total}


@router.post("", response_model=QuestionResponse, status_code=201)
def create_question(data: QuestionInput, teacher: TeacherUser, db: DbSession) -> Question:
    return question_service.create_question(db, data, teacher)


@router.get("/import-template")
def download_template(
    _teacher: TeacherUser, db: DbSession, format: Literal["xlsx", "csv"] = "xlsx"
) -> Response:
    """Download an example file for the bulk upload."""
    subjects = list_subjects(db, include_inactive=False)
    if format == "xlsx":
        content, media_type = question_file_service.create_excel_template(subjects), EXCEL_TYPE
    else:
        content, media_type = question_file_service.create_csv_template(subjects), "text/csv"
    headers = {"Content-Disposition": f'attachment; filename="question-template.{format}"'}
    return Response(content, media_type=media_type, headers=headers)


@router.post("/import")
def import_questions(file: UploadFile, teacher: TeacherUser, db: DbSession) -> ImportReport:
    """Import a file. The report lists every wrong row."""
    # One extra byte is enough to notice a file that is too large.
    content = file.file.read(question_file_service.MAX_FILE_BYTES + 1)
    return question_import_service.import_questions(db, file.filename or "", content, teacher)


@router.put("/{question_id}", response_model=QuestionResponse)
def update_question(
    question_id: int, data: QuestionInput, teacher: TeacherUser, db: DbSession
) -> Question:
    return question_service.update_question(db, question_id, data, teacher)


@router.delete("/{question_id}", status_code=204)
def delete_question(question_id: int, teacher: TeacherUser, db: DbSession) -> None:
    question_service.delete_question(db, question_id, teacher)
