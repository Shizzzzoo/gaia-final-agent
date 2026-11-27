import tempfile
import unittest
from pathlib import Path

from attachments import extract_text


class AttachmentTests(unittest.TestCase):
    def test_text_preserves_unicode_and_removes_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            path.write_text("\ufeffSão Paulo, 42", encoding="utf-8")
            self.assertEqual(extract_text(path), "São Paulo, 42")

    def test_spreadsheet_retains_sheet_names_and_zero(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.xlsx"
            book = Workbook()
            book.active.title = "Sales"
            book.active.append(["Name", "Count"])
            book.active.append(["Example", 0])
            book.save(path)
            book.close()
            text = extract_text(path)
            self.assertIn("Sheet: Sales", text)
            self.assertIn("Example,0", text)

    def test_unsupported_file_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            extract_text("archive.zip")


if __name__ == "__main__":
    unittest.main()
