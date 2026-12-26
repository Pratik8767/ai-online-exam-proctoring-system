"""Creates the PDF scorecard."""

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table

from app.core.config import settings
from app.schemas.result import StudentResult
from app.services.review_service import format_decimal

STYLES = getSampleStyleSheet()
LINE_COLOR = colors.HexColor("#d5dbe6")
HEADER_COLOR = colors.HexColor("#e5eefb")
MAX_QUESTION_LENGTH = 200


def create_scorecard(result: StudentResult) -> bytes:
    """Return the scorecard as a PDF file."""
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, title=f"Scorecard - {result.exam_title}", author=settings.app_name
    )
    document.build(
        [
            make_paragraph(settings.app_name, "Title"),
            make_paragraph("Scorecard", "Heading2"),
            create_summary_table(result),
            Spacer(1, 8 * mm),
            make_paragraph("Marks by question", "Heading3"),
            create_marks_table(result),
        ]
    )
    return buffer.getvalue()


def make_paragraph(text: str, style: str = "BodyText") -> Paragraph:
    """Create text that wraps. Special characters are escaped because ReportLab reads tags."""
    return Paragraph(escape(text), STYLES[style])


def create_summary_table(result: StudentResult) -> Flowable:
    score = f"{format_decimal(result.score)} / {format_decimal(result.max_score)}"
    rank = f"{result.rank} of {result.ranked_count}" if result.rank else "Not ranked"
    details = [
        ("Student", result.student_name),
        ("Exam", result.exam_title),
        ("Subject", result.subject_name),
        # Shown in the timezone of the server.
        ("Submitted", result.submitted_at.astimezone().strftime("%d %b %Y, %I:%M %p")),
        ("Score", score),
        ("Percentage", f"{result.percentage}%"),
        ("Pass percentage", f"{format_decimal(result.pass_percentage)}%"),
        ("Rank", rank),
        ("Result", describe_outcome(result)),
    ]
    rows = [[label, make_paragraph(value)] for label, value in details]
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, LINE_COLOR),
        ("BACKGROUND", (0, 0), (0, -1), HEADER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    return Table(rows, colWidths=[45 * mm, 115 * mm], style=style)


def describe_outcome(result: StudentResult) -> str:
    if result.is_disqualified:
        return "DISQUALIFIED"
    return "PASS" if result.is_passed else "FAIL"


def create_marks_table(result: StudentResult) -> Flowable:
    rows = [["No.", "Question", "Marks", "Out of"]]
    for number, question in enumerate(result.questions, start=1):
        text = question.text
        if len(text) > MAX_QUESTION_LENGTH:
            text = f"{text[:MAX_QUESTION_LENGTH]}..."
        rows.append(
            [
                str(number),
                make_paragraph(text),
                format_decimal(question.awarded_marks),
                format_decimal(question.max_marks),
            ]
        )
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, LINE_COLOR),
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_COLOR),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    widths = [12 * mm, 108 * mm, 20 * mm, 20 * mm]
    return Table(rows, colWidths=widths, style=style, repeatRows=1)
