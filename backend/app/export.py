import io
from docx import Document


def export_txt(formatted_output: str) -> bytes:
    return formatted_output.encode("utf-8")


def export_docx(formatted_output: str) -> bytes:
    doc = Document()
    for raw_line in formatted_output.split("\n"):
        doc.add_paragraph(raw_line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
