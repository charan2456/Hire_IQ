"""
PDF/DOCX Resume Parser Tool
Primary: PyMuPDF for fast text extraction with layout preservation.
Fallback: pdfplumber for complex table structures.
DOCX: python-docx for Word documents.
"""

import re
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
import pdfplumber
from docx import Document as DocxDocument

from src.utils.logging import get_logger

logger = get_logger(__name__)


class ResumeParser:
    """Extracts raw text and structural information from PDF/DOCX resumes."""

    # Section header patterns for resume parsing
    SECTION_PATTERNS = {
        "education": re.compile(
            r"(?i)^(?:education|academic|qualification|degree|university)", re.MULTILINE
        ),
        "experience": re.compile(
            r"(?i)^(?:experience|work\s*experience|employment|professional\s*experience|career)",
            re.MULTILINE,
        ),
        "projects": re.compile(
            r"(?i)^(?:projects?|personal\s*projects?|side\s*projects?|portfolio)", re.MULTILINE
        ),
        "skills": re.compile(
            r"(?i)^(?:skills?|technical\s*skills?|core\s*competenc|technologies|tech\s*stack)",
            re.MULTILINE,
        ),
        "certifications": re.compile(
            r"(?i)^(?:certifications?|licenses?|accreditations?|credentials?)", re.MULTILINE
        ),
        "summary": re.compile(
            r"(?i)^(?:summary|objective|about\s*me|profile|professional\s*summary)", re.MULTILINE
        ),
        "achievements": re.compile(
            r"(?i)^(?:achievements?|awards?|honors?|accomplishments?)", re.MULTILINE
        ),
        "publications": re.compile(
            r"(?i)^(?:publications?|papers?|research)", re.MULTILINE
        ),
    }

    def parse(self, file_path: str) -> dict:
        """
        Parse a resume file and return extracted text with metadata.

        Returns:
            {
                "full_text": str,
                "pages": [{"text": str, "page_num": int}],
                "sections": {"education": str, "experience": str, ...},
                "tables": [{"page": int, "data": list}],
                "metadata": {"filename": str, "pages": int, "file_type": str},
            }
        """
        ext = Path(file_path).suffix.lower()
        logger.info("parsing_resume", file_path=file_path, file_type=ext)

        if ext == ".pdf":
            result = self._parse_pdf(file_path)
        elif ext in (".docx", ".doc"):
            result = self._parse_docx(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}. Expected .pdf or .docx")

        # Identify sections from full text
        result["sections"] = self._identify_sections(result["full_text"])
        result["metadata"]["filename"] = Path(file_path).name

        logger.info(
            "resume_parsed",
            filename=result["metadata"]["filename"],
            pages=result["metadata"]["pages"],
            sections_found=list(result["sections"].keys()),
        )
        return result

    def _parse_pdf(self, path: str) -> dict:
        """Extract text from PDF using PyMuPDF, tables with pdfplumber."""
        pages = []
        tables = []

        # --- PyMuPDF for text extraction (fast + accurate) ---
        doc = fitz.open(path)
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            pages.append({"text": text.strip(), "page_num": page_num + 1})
        doc.close()

        # --- pdfplumber for table extraction (backup) ---
        try:
            with pdfplumber.open(path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    if page_tables:
                        for table in page_tables:
                            tables.append({"page": page_num + 1, "data": table})
        except Exception as e:
            logger.warning("pdfplumber_table_extraction_failed", error=str(e))

        full_text = "\n\n".join(p["text"] for p in pages if p["text"])

        return {
            "full_text": full_text,
            "pages": pages,
            "tables": tables,
            "sections": {},
            "metadata": {"pages": len(pages), "file_type": "pdf"},
        }

    def _parse_docx(self, path: str) -> dict:
        """Extract text from DOCX using python-docx."""
        doc = DocxDocument(path)
        paragraphs = []
        tables = []

        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())

        # Extract tables
        for table_idx, table in enumerate(doc.tables):
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            if table_data:
                tables.append({"page": 1, "data": table_data})

        full_text = "\n".join(paragraphs)

        return {
            "full_text": full_text,
            "pages": [{"text": full_text, "page_num": 1}],
            "tables": tables,
            "sections": {},
            "metadata": {"pages": 1, "file_type": "docx"},
        }

    def _identify_sections(self, text: str) -> dict:
        """Identify resume sections from text using pattern matching."""
        sections = {}
        lines = text.split("\n")

        # Find section boundaries
        section_starts = []
        for i, line in enumerate(lines):
            for section_name, pattern in self.SECTION_PATTERNS.items():
                if pattern.search(line.strip()):
                    section_starts.append((i, section_name))
                    break

        # Sort by line number
        section_starts.sort(key=lambda x: x[0])

        # Extract section content
        for idx, (start_line, section_name) in enumerate(section_starts):
            if idx + 1 < len(section_starts):
                end_line = section_starts[idx + 1][0]
            else:
                end_line = len(lines)

            section_text = "\n".join(lines[start_line:end_line]).strip()
            sections[section_name] = section_text

        return sections

    def chunk_for_embedding(
        self, parsed_resume: dict, candidate_id: str, candidate_name: str, chunk_size: int = 500
    ) -> list[dict]:
        """
        Chunk a parsed resume for ChromaDB embedding.

        Returns list of chunks with metadata for citation support.
        """
        chunks = []

        # Chunk by section first (semantic chunking)
        for section_name, section_text in parsed_resume.get("sections", {}).items():
            if not section_text:
                continue

            # Split long sections into smaller chunks
            words = section_text.split()
            for i in range(0, len(words), chunk_size):
                chunk_text = " ".join(words[i : i + chunk_size])
                if len(chunk_text) > 50:  # Skip tiny fragments
                    chunks.append(
                        {
                            "text": chunk_text,
                            "metadata": {
                                "candidate_id": candidate_id,
                                "candidate_name": candidate_name,
                                "section": section_name,
                                "chunk_index": len(chunks),
                                "page_number": 1,  # Approximate
                            },
                        }
                    )

        # If no sections identified, chunk the full text
        if not chunks:
            words = parsed_resume.get("full_text", "").split()
            for i in range(0, len(words), chunk_size):
                chunk_text = " ".join(words[i : i + chunk_size])
                if len(chunk_text) > 50:
                    chunks.append(
                        {
                            "text": chunk_text,
                            "metadata": {
                                "candidate_id": candidate_id,
                                "candidate_name": candidate_name,
                                "section": "full_text",
                                "chunk_index": len(chunks),
                                "page_number": 1,
                            },
                        }
                    )

        logger.info(
            "resume_chunked",
            candidate_id=candidate_id,
            total_chunks=len(chunks),
            sections=list(parsed_resume.get("sections", {}).keys()),
        )
        return chunks
