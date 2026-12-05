"""Document text extraction module for DEV ECHO.

Supports extracting text from PDF, DOCX, and TXT files into a consistent
structured dictionary format without external AI API dependencies.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import docx
import fitz  # PyMuPDF

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def _build_result(
    filename: str,
    file_type: str,
    text: str = "",
    pages: Optional[List[Dict[str, Any]]] = None,
    status: str = "success",
    error: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a consistent extraction result dictionary."""
    return {
        "filename": filename,
        "file_type": file_type,
        "text": text,
        "pages": pages if pages is not None else [],
        "status": status,
        "error": error,
    }


def extract_pdf_text(file_path: Path) -> Dict[str, Any]:
    """Extract text page by page from a PDF file using PyMuPDF.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Structured dictionary with extracted text, 1-based page info, and status.
    """
    filename = file_path.name
    pages: List[Dict[str, Any]] = []
    text_parts: List[str] = []

    try:
        with fitz.open(file_path) as doc:
            for page_index in range(len(doc)):
                page_number = page_index + 1
                page_text = doc[page_index].get_text("text").strip()
                pages.append(
                    {
                        "page_number": page_number,
                        "text": page_text,
                    }
                )
                if page_text:
                    text_parts.append(page_text)
    except Exception as exc:
        return _build_result(
            filename=filename,
            file_type="pdf",
            status="error",
            error=f"Failed to read PDF: {exc}",
        )

    full_text = "\n\n".join(text_parts).strip()
    status = "success" if full_text else "empty"
    return _build_result(
        filename=filename,
        file_type="pdf",
        text=full_text,
        pages=pages,
        status=status,
    )


def extract_docx_text(file_path: Path) -> Dict[str, Any]:
    """Extract paragraphs and table contents from a DOCX file.

    Args:
        file_path: Path to the DOCX file.

    Returns:
        Structured dictionary with extracted text and status.
    """
    filename = file_path.name
    sections: List[str] = []

    try:
        document = docx.Document(str(file_path))

        for paragraph in document.paragraphs:
            para_text = paragraph.text.strip()
            if para_text:
                sections.append(para_text)

        for table in document.tables:
            table_rows: List[str] = []
            for row in table.rows:
                cell_texts = [cell.text.strip() for cell in row.cells]
                if any(cell_texts):
                    table_rows.append(" | ".join(cell_texts))
            if table_rows:
                sections.append("\n".join(table_rows))
    except Exception as exc:
        return _build_result(
            filename=filename,
            file_type="docx",
            status="error",
            error=f"Failed to read DOCX: {exc}",
        )

    full_text = "\n\n".join(sections).strip()
    status = "success" if full_text else "empty"
    pages = [{"page_number": 1, "text": full_text}] if full_text else []
    return _build_result(
        filename=filename,
        file_type="docx",
        text=full_text,
        pages=pages,
        status=status,
    )


def extract_txt_text(file_path: Path) -> Dict[str, Any]:
    """Extract text from a TXT file, handling UTF-8 BOM and decoding errors safely.

    Args:
        file_path: Path to the TXT file.

    Returns:
        Structured dictionary with extracted text and status.
    """
    filename = file_path.name

    try:
        raw_text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except Exception as exc:
        return _build_result(
            filename=filename,
            file_type="txt",
            status="error",
            error=f"Failed to read TXT: {exc}",
        )

    full_text = raw_text.strip()
    status = "success" if full_text else "empty"
    pages = [{"page_number": 1, "text": full_text}] if full_text else []
    return _build_result(
        filename=filename,
        file_type="txt",
        text=full_text,
        pages=pages,
        status=status,
    )


def extract_text(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Validate a document file and extract its text content.

    Supports PDF, DOCX, and TXT files. Returns a structured dictionary
    without raising exceptions for missing, unsupported, or corrupted files.

    Args:
        file_path: Path to the target document.

    Returns:
        Structured dictionary containing filename, file_type, text, pages,
        status, and error.
    """
    path = Path(file_path)
    filename = path.name
    extension = path.suffix.lower()
    file_type = extension.lstrip(".")

    if not path.exists() or not path.is_file():
        return _build_result(
            filename=filename,
            file_type=file_type,
            status="error",
            error=f"File not found: {path}",
        )

    if extension not in SUPPORTED_EXTENSIONS:
        return _build_result(
            filename=filename,
            file_type=file_type,
            status="error",
            error=f"Unsupported file extension: '{extension}'. Supported: PDF, DOCX, TXT.",
        )

    if extension == ".pdf":
        return extract_pdf_text(path)
    if extension == ".docx":
        return extract_docx_text(path)
    return extract_txt_text(path)
