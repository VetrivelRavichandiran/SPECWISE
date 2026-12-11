"""SPECWISE Document Processing Service"""
import os
import uuid
import fitz  # PyMuPDF
from pathlib import Path
from app.core.config import settings
from app.models import Document, DocumentStatus
from sqlalchemy.orm import Session


def validate_file(file: bytes, filename: str) -> tuple[bool, str]:
    """Validate uploaded file format and size"""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    allowed = settings.allowed_extensions_set
    if ext not in allowed:
        return False, f"File type '{ext}' not allowed. Allowed: {', '.join(allowed)}"
    if len(file) > settings.MAX_FILE_SIZE:
        return False, f"File too large. Maximum size: {settings.MAX_FILE_SIZE // (1024*1024)}MB"
    if len(file) == 0:
        return False, "File is empty"
    return True, ""


def extract_pdf_text(file_path: str) -> tuple[str, int]:
    """Extract text from PDF using PyMuPDF"""
    try:
        doc = fitz.open(file_path)
        page_count = len(doc)
        text_parts = []
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            if text.strip():
                text_parts.append(f"--- Page {page_num} ---\n{text}")
        doc.close()
        return "\n\n".join(text_parts), page_count
    except Exception as e:
        raise ValueError(f"Failed to extract PDF text: {str(e)}")


def extract_docx_text(file_path: str) -> tuple[str, int]:
    """Extract text from DOCX using python-docx"""
    try:
        from docx import Document
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs), 1
    except Exception as e:
        raise ValueError(f"Failed to extract DOCX text: {str(e)}")


def extract_text_text(file_path: str) -> tuple[str, int]:
    """Extract text from TXT/MD files"""
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return content, 1
    except Exception as e:
        raise ValueError(f"Failed to read text file: {str(e)}")


def process_document(db: Session, doc: Document, file_bytes: bytes) -> bool:
    """Process a document: save file, extract text, update status"""
    if doc.version is None:
        doc.version = 1
    ext = doc.file_type
    storage_path = os.path.join(settings.UPLOAD_DIR, doc.storage_path)
    os.makedirs(os.path.dirname(storage_path), exist_ok=True)

    with open(storage_path, "wb") as f:
        f.write(file_bytes)

    try:
        doc.status = DocumentStatus.PROCESSING
        db.commit()

        if ext == "pdf":
            text, pages = extract_pdf_text(storage_path)
        elif ext == "docx":
            text, pages = extract_docx_text(storage_path)
        else:  # txt, md, markdown
            text, pages = extract_text_text(storage_path)

        if not text.strip():
            doc.status = DocumentStatus.FAILED
            doc.error_message = "No text could be extracted from the document"
        else:
            doc.extracted_text = text
            doc.page_count = pages
            doc.status = DocumentStatus.PROCESSED

        db.commit()
        return doc.status == DocumentStatus.PROCESSED

    except Exception as e:
        doc.status = DocumentStatus.FAILED
        doc.error_message = str(e)
        db.commit()
        return False


def reprocess_document(db: Session, doc: Document) -> bool:
    """Re-run text extraction from the stored file and bump the version."""
    path = get_document_path(doc)
    if not os.path.exists(path):
        doc.status = DocumentStatus.FAILED
        doc.error_message = "Stored file not found on disk"
        db.commit()
        return False
    with open(path, "rb") as handle:
        content = handle.read()
    doc.version = (doc.version or 1) + 1
    return process_document(db, doc, content)


def get_document_path(doc: Document) -> str:
    """Get absolute path to a document file"""
    return os.path.join(settings.UPLOAD_DIR, doc.storage_path)


def delete_document_file(doc: Document):
    """Delete a document's file from disk"""
    path = get_document_path(doc)
    if os.path.exists(path):
        os.remove(path)
