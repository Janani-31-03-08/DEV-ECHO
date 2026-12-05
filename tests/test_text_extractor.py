"""Unit tests for ai_engine.document_ai.text_extractor."""

import tempfile
import unittest
from pathlib import Path

import docx
import fitz

from ai_engine.document_ai.text_extractor import extract_text


class TestTextExtractor(unittest.TestCase):
    """Test cases for PDF, DOCX, TXT extraction and error handling."""

    def test_extract_pdf_multipage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "sample.pdf"
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((72, 72), "Page one content.")
            page2 = doc.new_page()
            page2.insert_text((72, 72), "Page two content.")
            doc.save(pdf_path)
            doc.close()

            result = extract_text(pdf_path)

            self.assertEqual(result["filename"], "sample.pdf")
            self.assertEqual(result["file_type"], "pdf")
            self.assertEqual(result["status"], "success")
            self.assertIsNone(result["error"])
            self.assertIn("Page one content.", result["text"])
            self.assertIn("Page two content.", result["text"])
            self.assertEqual(len(result["pages"]), 2)
            self.assertEqual(result["pages"][0]["page_number"], 1)
            self.assertEqual(result["pages"][1]["page_number"], 2)

    def test_extract_pdf_corrupted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "corrupted.pdf"
            pdf_path.write_bytes(b"not a valid pdf")

            result = extract_text(pdf_path)

            self.assertEqual(result["filename"], "corrupted.pdf")
            self.assertEqual(result["file_type"], "pdf")
            self.assertEqual(result["status"], "error")
            self.assertIsNotNone(result["error"])

    def test_extract_docx_paragraphs_and_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            docx_path = Path(tmp_dir) / "sample.docx"
            document = docx.Document()
            document.add_paragraph("Engineering Decision Record")
            table = document.add_table(rows=2, cols=2)
            table.cell(0, 0).text = "Component"
            table.cell(0, 1).text = "Status"
            table.cell(1, 0).text = "AI Engine"
            table.cell(1, 1).text = "Active"
            document.save(str(docx_path))

            result = extract_text(docx_path)

            self.assertEqual(result["filename"], "sample.docx")
            self.assertEqual(result["file_type"], "docx")
            self.assertEqual(result["status"], "success")
            self.assertIsNone(result["error"])
            self.assertIn("Engineering Decision Record", result["text"])
            self.assertIn("Component | Status", result["text"])
            self.assertIn("AI Engine | Active", result["text"])

    def test_extract_txt_utf8_and_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            txt_path = Path(tmp_dir) / "notes.txt"
            txt_path.write_bytes(b"\xef\xbb\xbfHello DEV ECHO\nLine 2")

            result = extract_text(txt_path)

            self.assertEqual(result["filename"], "notes.txt")
            self.assertEqual(result["file_type"], "txt")
            self.assertEqual(result["status"], "success")
            self.assertIsNone(result["error"])
            self.assertEqual(result["text"], "Hello DEV ECHO\nLine 2")

    def test_unsupported_file_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_path = Path(tmp_dir) / "data.csv"
            csv_path.write_text("a,b,c", encoding="utf-8")

            result = extract_text(csv_path)

            self.assertEqual(result["filename"], "data.csv")
            self.assertEqual(result["file_type"], "csv")
            self.assertEqual(result["status"], "error")
            self.assertIn("Unsupported file extension", result["error"])

    def test_missing_file(self) -> None:
        result = extract_text("non_existent_document.pdf")

        self.assertEqual(result["filename"], "non_existent_document.pdf")
        self.assertEqual(result["file_type"], "pdf")
        self.assertEqual(result["status"], "error")
        self.assertIn("File not found", result["error"])


if __name__ == "__main__":
    unittest.main()
