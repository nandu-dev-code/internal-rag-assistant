import os
import re
import hashlib
from typing import Tuple, List, Optional
from pypdf import PdfReader
from docx import Document as DocxDocument
import openpyxl

SUPPORTED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
    "text/csv": ".csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx"
}

def compute_sha256(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

class ExtractedSection:
    def __init__(self, content: str, page_number: Optional[int] = None, section_title: Optional[str] = None):
        self.content = content.strip()
        self.page_number = page_number
        self.section_title = section_title or "General"

def extract_text_from_file(file_path: str, mime_type: str) -> List[ExtractedSection]:
    """
    Extracts structured policy sections with clear section headers and page/sheet tracking.
    Preserves all policy sections individually instead of compressing into a single giant block.
    """
    sections: List[ExtractedSection] = []

    if mime_type == "text/plain" or mime_type == "text/csv":
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        
        # Split on markdown headings or double newlines with distinct topic headers
        current_title = "Document Content"
        current_buffer: List[str] = []

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#") or (stripped.endswith(":") and len(stripped) < 60):
                if current_buffer:
                    sections.append(ExtractedSection(
                        content="\n".join(current_buffer),
                        page_number=1,
                        section_title=current_title
                    ))
                    current_buffer = []
                current_title = stripped.lstrip("#").rstrip(":").strip() or "General"
            elif stripped:
                current_buffer.append(stripped)

        if current_buffer:
            sections.append(ExtractedSection(
                content="\n".join(current_buffer),
                page_number=1,
                section_title=current_title
            ))

        if not sections:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
                if content.strip():
                    sections.append(ExtractedSection(content=content, page_number=1, section_title="Main Content"))

    elif mime_type == "application/pdf":
        reader = PdfReader(file_path)
        if reader.is_encrypted:
            raise ValueError("Password-protected or encrypted PDF files are not supported.")
        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                # Break down long PDF page text into distinct paragraph sections if available
                paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
                if len(paragraphs) > 1:
                    for p_idx, p in enumerate(paragraphs):
                        sections.append(ExtractedSection(
                            content=p,
                            page_number=idx + 1,
                            section_title=f"Page {idx + 1} - Section {p_idx + 1}"
                        ))
                else:
                    sections.append(ExtractedSection(
                        content=text.strip(),
                        page_number=idx + 1,
                        section_title=f"Page {idx + 1}"
                    ))
        if not sections:
            raise ValueError("Text extraction could not be completed (e.g. scanned image PDF without OCR configured).")

    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        doc = DocxDocument(file_path)
        current_title = "Document Overview"
        current_paragraphs: List[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # Check if this paragraph is a Heading or Title style
            style_name = para.style.name.lower()
            if "heading" in style_name or "title" in style_name:
                # Save prior section if it contains text
                if current_paragraphs:
                    sections.append(ExtractedSection(
                        content=" ".join(current_paragraphs),
                        page_number=1,
                        section_title=current_title
                    ))
                    current_paragraphs = []
                current_title = text
            else:
                current_paragraphs.append(text)

        if current_paragraphs:
            sections.append(ExtractedSection(
                content=" ".join(current_paragraphs),
                page_number=1,
                section_title=current_title
            ))

    elif mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
        wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
        for sheet_idx, sheet_name in enumerate(wb.sheetnames):
            ws = wb[sheet_name]
            rows_text = []
            for row in ws.iter_rows(values_only=True):
                non_empty = [str(cell) for cell in row if cell is not None]
                if non_empty:
                    rows_text.append(" | ".join(non_empty))
            if rows_text:
                sections.append(ExtractedSection(
                    content="\n".join(rows_text),
                    page_number=sheet_idx + 1,
                    section_title=f"Sheet: {sheet_name}"
                ))

    else:
        raise ValueError(f"Unsupported file format: {mime_type}")

    return sections

def chunk_text(sections: List[ExtractedSection], max_chunk_words: int = 150, overlap_words: int = 25) -> List[dict]:
    """
    Chunks document sections into semantic, bounded passages with clean section metadata.
    Avoids oversized multi-page chunks so retrieval is precise and relevant.
    """
    chunks = []
    chunk_index = 0
    for sec in sections:
        words = sec.content.split()
        if not words:
            continue

        # If section is already compact, keep as a single clean chunk
        if len(words) <= max_chunk_words:
            chunks.append({
                "chunk_index": chunk_index,
                "content": sec.content,
                "page_number": sec.page_number,
                "section_title": sec.section_title
            })
            chunk_index += 1
            continue

        start = 0
        while start < len(words):
            end = min(start + max_chunk_words, len(words))
            chunk_words = words[start:end]
            chunk_content = " ".join(chunk_words)
            chunks.append({
                "chunk_index": chunk_index,
                "content": chunk_content,
                "page_number": sec.page_number,
                "section_title": sec.section_title
            })
            chunk_index += 1
            if end == len(words):
                break
            start += max_chunk_words - overlap_words

    return chunks
