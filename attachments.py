"""Read only the file downloaded for the current task; no agent-controlled paths."""
import csv
import io
from pathlib import Path

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
AUDIO_SUFFIXES = {".mp3", ".wav", ".flac", ".m4a", ".ogg"}


def extract_text(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        return "\n\n".join(f"Page {i + 1}\n{page.extract_text() or ''}"
                           for i, page in enumerate(PdfReader(path).pages))
    if suffix in {".xlsx", ".xlsm"}:
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        output = io.StringIO()
        try:
            writer = csv.writer(output)
            for sheet in book:
                output.write(f"\nSheet: {sheet.title}\n")
                for row in sheet.iter_rows(values_only=True):
                    writer.writerow(["" if value is None else str(value) for value in row])
        finally:
            book.close()
        return output.getvalue()
    if suffix == ".docx":
        from docx import Document
        document = Document(path)
        paragraphs = [p.text for p in document.paragraphs]
        tables = [" | ".join(cell.text for cell in row.cells)
                  for table in document.tables for row in table.rows]
        return "\n".join(paragraphs + tables)
    if suffix in {".txt", ".csv", ".json", ".md", ".py", ".xml", ".html", ".jsonl"}:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    raise ValueError(f"Unsupported attachment type: {suffix}")
