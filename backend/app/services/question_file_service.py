"""Reads question files (Excel or CSV) into rows, and creates the template file."""

import csv
import io
import zipfile
from collections.abc import Iterable
from typing import Any
from xml.etree.ElementTree import ParseError

from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from app.core.errors import InvalidRequestError
from app.models import Subject

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_UNPACKED_BYTES = 50 * 1024 * 1024
MAX_ROWS = 500

OPTION_LETTERS = "ABCDEF"
OPTION_COLUMNS = [f"option_{letter.lower()}" for letter in OPTION_LETTERS]
COLUMNS = [
    "subject_code", "topic", "difficulty", "type", "question",
    *OPTION_COLUMNS,
    "correct_answer", "tolerance", "model_answer", "keywords",
]  # fmt: skip

EXAMPLE_ROWS = [
    {"topic": "Basics", "difficulty": "easy", "type": "single_choice",
     "question": "How many bits are in one byte?", "option_a": "4", "option_b": "8",
     "option_c": "16", "correct_answer": "B"},
    {"topic": "Basics", "difficulty": "medium", "type": "multiple_choice",
     "question": "Which of these are even numbers?", "option_a": "2", "option_b": "3",
     "option_c": "4", "correct_answer": "A,C"},
    {"topic": "Basics", "difficulty": "easy", "type": "true_false",
     "question": "RAM loses its data when the power is off.", "correct_answer": "True"},
    {"topic": "Basics", "difficulty": "medium", "type": "numerical",
     "question": "What is 10 divided by 4?", "correct_answer": "2.5", "tolerance": "0.01"},
    {"topic": "Basics", "difficulty": "hard", "type": "descriptive",
     "question": "What is an operating system?",
     "model_answer": "System software that manages hardware and runs programs.",
     "keywords": "software, hardware, programs"},
]  # fmt: skip

# A row number from the file, with the text of each column.
FileRow = tuple[int, dict[str, str]]


def read_rows(filename: str, content: bytes) -> list[FileRow]:
    """Return the filled rows of an uploaded file."""
    if len(content) > MAX_FILE_BYTES:
        raise InvalidRequestError("The file is larger than 2 MB.")
    name = filename.lower()
    if name.endswith(".xlsx"):
        return collect_rows(read_excel(content))
    if name.endswith(".csv"):
        return collect_rows(read_csv(content))
    raise InvalidRequestError("Upload an .xlsx or .csv file.")


def read_excel(content: bytes) -> list[list[Any]]:
    """Read the first sheet of an Excel file."""
    unreadable = InvalidRequestError("This is not a readable Excel file.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            # A small file can unpack to a huge size, so check before opening it.
            if sum(item.file_size for item in archive.infolist()) > MAX_UNPACKED_BYTES:
                raise unreadable
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.worksheets[0]
        return [list(row) for row in sheet.iter_rows(values_only=True)]
    except (zipfile.BadZipFile, InvalidFileException, ParseError, KeyError, IndexError, ValueError):
        raise unreadable from None


def read_csv(content: bytes) -> list[list[Any]]:
    """Read a CSV file saved as UTF-8 or in the usual Windows format."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252", errors="replace")
    try:
        return list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error:
        raise InvalidRequestError("This is not a readable CSV file.") from None


def collect_rows(raw_rows: list[list[Any]]) -> list[FileRow]:
    """Match cells to the header names and skip empty rows."""
    header = [cell_text(cell).lower() for cell in raw_rows[0]] if raw_rows else []
    missing = [column for column in COLUMNS if column not in header]
    if missing:
        raise InvalidRequestError(f"Missing columns: {', '.join(missing)}. Use the template.")

    rows = []
    for number, cells in enumerate(raw_rows[1:], start=2):
        values = [cell_text(cell) for cell in cells]
        if any(values):
            row = dict.fromkeys(COLUMNS, "") | dict(zip(header, values))
            rows.append((number, row))
    if not rows:
        raise InvalidRequestError("The file has no questions.")
    if len(rows) > MAX_ROWS:
        raise InvalidRequestError(f"The file has more than {MAX_ROWS} questions.")
    return rows


def cell_text(value: Any) -> str:
    """Turn a cell into text. Excel stores 5 as 5.0, which must not reach the student."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def create_excel_template(subjects: Iterable[Subject]) -> bytes:
    """Create a workbook with example questions and the list of subject codes."""
    subjects = list(subjects)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Questions"
    for row in get_template_rows(subjects):
        sheet.append(row)
    sheet.freeze_panes = "A2"
    for column in "ABCDEFGHIJKLMNO":
        sheet.column_dimensions[column].width = 18

    code_sheet = workbook.create_sheet("Subject codes")
    code_sheet.append(["code", "name"])
    for subject in subjects:
        code_sheet.append([subject.code, subject.name])

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def create_csv_template(subjects: Iterable[Subject]) -> bytes:
    """Create the same example questions as a CSV file."""
    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows(get_template_rows(list(subjects)))
    return buffer.getvalue().encode("utf-8-sig")


def get_template_rows(subjects: list[Subject]) -> list[list[str]]:
    """Return the header and one example of each question type."""
    code = subjects[0].code if subjects else "SUBJECT"
    examples = [{"subject_code": code} | example for example in EXAMPLE_ROWS]
    return [COLUMNS] + [[example.get(column, "") for column in COLUMNS] for example in examples]
