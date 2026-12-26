"""Draws the PDF certificate with its QR code."""

import io

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from app.core.config import settings
from app.schemas.certificate import CertificateDetails

PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)
CENTER = PAGE_WIDTH / 2
MAX_TEXT_WIDTH = PAGE_WIDTH - 60 * mm
MIN_FONT_SIZE = 9
MAIN_COLOR = colors.HexColor("#1f5fbf")
TEXT_COLOR = colors.HexColor("#1c2536")
MUTED_COLOR = colors.HexColor("#5b6780")
QR_SIZE = 34 * mm


def create_certificate_pdf(certificate: CertificateDetails, verify_url: str) -> bytes:
    """Return the certificate as a PDF file."""
    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    canvas.setTitle(f"Certificate {certificate.code}")
    draw_border(canvas)
    draw_text(canvas, certificate)
    draw_verification(canvas, certificate.code, verify_url)
    canvas.save()
    return buffer.getvalue()


def draw_border(canvas: Canvas) -> None:
    canvas.setStrokeColor(MAIN_COLOR)
    for margin, line_width in ((10 * mm, 3), (13 * mm, 0.75)):
        canvas.setLineWidth(line_width)
        canvas.rect(margin, margin, PAGE_WIDTH - 2 * margin, PAGE_HEIGHT - 2 * margin)


def draw_text(canvas: Canvas, certificate: CertificateDetails) -> None:
    # Dates are shown in the timezone of the server.
    exam_date = certificate.exam_date.astimezone().strftime("%d %B %Y")
    details = f"{certificate.subject_name}  |  {certificate.percentage}%  |  {exam_date}"
    draw_centered(canvas, settings.app_name, 178, 14, MUTED_COLOR)
    draw_centered(canvas, "Certificate of Achievement", 157, 34, MAIN_COLOR, "Helvetica-Bold")
    draw_centered(canvas, "This certificate is presented to", 138, 13, MUTED_COLOR)
    draw_centered(canvas, certificate.student_name, 121, 28, TEXT_COLOR, "Helvetica-Bold")
    draw_centered(canvas, "for passing the examination", 106, 13, MUTED_COLOR)
    draw_centered(canvas, certificate.exam_title, 92, 20, TEXT_COLOR, "Helvetica-Bold")
    draw_centered(canvas, details, 80, 12, TEXT_COLOR)


def draw_centered(
    canvas: Canvas,
    text: str,
    height_mm: float,
    font_size: float,
    color: colors.Color,
    font: str = "Helvetica",
) -> None:
    """Draw one centered line. A long text gets a smaller font, then it is cut."""
    while font_size > MIN_FONT_SIZE and stringWidth(text, font, font_size) > MAX_TEXT_WIDTH:
        font_size -= 1
    if stringWidth(text, font, font_size) > MAX_TEXT_WIDTH:
        while stringWidth(f"{text}...", font, font_size) > MAX_TEXT_WIDTH:
            text = text[:-1]
        text = f"{text}..."
    canvas.setFont(font, font_size)
    canvas.setFillColor(color)
    canvas.drawCentredString(CENTER, height_mm * mm, text)


def draw_verification(canvas: Canvas, code: str, verify_url: str) -> None:
    image_file = io.BytesIO()
    qrcode.make(verify_url).save(image_file, format="PNG")
    canvas.drawImage(
        ImageReader(image_file), CENTER - QR_SIZE / 2, 36 * mm, width=QR_SIZE, height=QR_SIZE
    )
    draw_centered(canvas, f"Certificate code: {code}", 30, 11, TEXT_COLOR, "Helvetica-Bold")
    draw_centered(canvas, f"Scan the QR code or open {verify_url}", 24, 9, MUTED_COLOR)
