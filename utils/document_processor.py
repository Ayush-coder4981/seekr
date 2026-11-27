"""Module 4: Advanced PDF, DOCX & ATS Document Processing Pipeline."""

from __future__ import annotations

import io
import re
from typing import BinaryIO

from docx import Document
from pypdf import PdfReader
import pdfplumber

from utils.models import ExtractionQualityReport


def _extract_pdf_links(reader: PdfReader) -> list[str]:
    links: list[str] = []
    for page in reader.pages:
        annots = page.get("/Annots") or []
        for annot_ref in annots:
            try:
                annot = annot_ref.get_object()
                action = annot.get("/A")
                if action and "/URI" in action:
                    uri = str(action["/URI"]).strip()
                    if uri and uri not in links:
                        links.append(uri)
            except Exception:
                continue
    return links


def _try_ocr_pdf(file_bytes: bytes) -> tuple[str, bool]:
    """Optional OCR fallback for scanned PDFs when pytesseract & pdf2image are installed."""
    try:
        from pdf2image import convert_from_bytes  # type: ignore
        import pytesseract  # type: ignore

        images = convert_from_bytes(file_bytes, dpi=200)
        ocr_pages = [pytesseract.image_to_string(img).strip() for img in images]
        combined = "\n\n".join(p for p in ocr_pages if p).strip()
        return combined, bool(combined)
    except Exception:
        return "", False


def analyze_extraction_quality(
    text: str,
    source_format: str = "text",
    page_count: int = 1,
    detected_hyperlinks: list[str] | None = None,
    ocr_used: bool = False,
    empty_pages: int = 0,
) -> ExtractionQualityReport:
    """Compute Extraction Quality Score & Extraction Confidence separately from ATS Compatibility."""
    links = list(detected_hyperlinks or [])
    for url in re.findall(r"https?://[^\s<>()]+", text):
        if url not in links:
            links.append(url)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    word_count = len(text.split())
    broken_chars = len(re.findall(r"[\uFFFD\u0000-\u0008\u000E-\u001F□■◆▲]", text))
    fragmented_words = len(re.findall(r"\b[A-Za-z]\s[A-Za-z]\s[A-Za-z]\s[A-Za-z]\b", text))
    short_ratio = (sum(1 for ln in lines if len(ln) <= 14) / len(lines)) if lines else 1.0
    pipe_lines = sum(1 for ln in lines if ln.count("|") >= 3)

    # Reading order risk: e.g., bullets appearing before header or education/skills scrambled
    reading_order_risk = False
    if lines:
        first_five = " ".join(lines[:5]).lower()
        if lines[0].startswith(("-", "•", "*")) or (
            "references" in first_five and "education" not in first_five and "summary" not in first_five
        ):
            reading_order_risk = True

    multi_column_risk = (short_ratio > 0.52 and len(lines) >= 10) or pipe_lines >= 4
    is_scanned_or_empty = word_count < 15

    warnings: list[str] = []
    score = 100
    if is_scanned_or_empty:
        score -= 70
        warnings.append("Very little or no selectable text extracted—PDF appears scanned or image-based.")
    elif word_count < 90:
        score -= 30
        warnings.append(f"Only {word_count} words extracted; document may be incomplete or graphic-heavy.")
    if empty_pages > 0:
        score -= min(30, empty_pages * 15)
        warnings.append(f"{empty_pages} page(s) contained no extractable text.")
    if broken_chars >= 3:
        score -= min(30, broken_chars * 4)
        warnings.append(f"Detected {broken_chars} broken/unreadable characters (icon fonts or encoding artifacts).")
    if fragmented_words >= 2:
        score -= min(25, fragmented_words * 6)
        warnings.append(f"Detected {fragmented_words} fragmented letter-spaced words (common in multi-column or text-box PDFs).")
    if multi_column_risk:
        score -= 15
        warnings.append("High ratio of short fragmented lines or table pipes—verify reading order in ATS parsers.")
    if reading_order_risk:
        score -= 15
        warnings.append("Possible reading-order scramble detected (bullet or trailing section appeared at top of extracted text).")
    if ocr_used:
        score -= 10
        warnings.append("Text was recovered via OCR fallback; verify names, dates, and URLs for minor OCR typos.")

    score = max(0, min(100, score))
    confidence = "High" if score >= 80 else "Medium" if score >= 55 else "Low"

    return ExtractionQualityReport(
        extraction_score=score,
        extraction_confidence=confidence,
        source_format=source_format,
        page_count=page_count,
        word_count=word_count,
        ocr_used=ocr_used,
        is_scanned_or_empty=is_scanned_or_empty,
        reading_order_risk=reading_order_risk,
        multi_column_risk=multi_column_risk,
        broken_char_count=broken_chars,
        fragmented_word_count=fragmented_words,
        detected_hyperlinks=links,
        warnings=warnings,
    )


def process_resume_document(uploaded_file: BinaryIO, filename: str) -> tuple[str, ExtractionQualityReport]:
    """Extract text, hyperlinks, and layout diagnostics from PDF, DOCX, or TXT."""
    raw = uploaded_file.read()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else "txt"
    links: list[str] = []
    page_count = 1
    empty_pages = 0
    ocr_used = False

    if ext == "pdf":
        parts: list[str] = []
        try:
            reader = PdfReader(io.BytesIO(raw))
            page_count = len(reader.pages)
            links = _extract_pdf_links(reader)
            for page in reader.pages:
                pt = (page.extract_text() or "").strip()
                if pt:
                    parts.append(pt)
                else:
                    empty_pages += 1
        except Exception:
            parts = []

        text = "\n\n".join(parts).strip()
        if len(text) < 50:
            try:
                plumber_parts = []
                empty_pages = 0
                with pdfplumber.open(io.BytesIO(raw)) as pdf:
                    page_count = len(pdf.pages)
                    for page in pdf.pages:
                        pt = (page.extract_text() or "").strip()
                        if pt:
                            plumber_parts.append(pt)
                        else:
                            empty_pages += 1
                text = "\n\n".join(plumber_parts).strip()
            except Exception:
                pass

        if len(text) < 40:
            ocr_text, did_ocr = _try_ocr_pdf(raw)
            if did_ocr:
                text = ocr_text
                ocr_used = True
                empty_pages = 0

        report = analyze_extraction_quality(text, "pdf", page_count, links, ocr_used, empty_pages)
        return text, report

    if ext == "docx":
        doc = Document(io.BytesIO(raw))
        paras = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    paras.append(" | ".join(cells))
        for rel in doc.part.rels.values():
            if "hyperlink" in rel.reltype and getattr(rel, "_target", None):
                links.append(str(rel._target))
        text = "\n".join(paras).strip()
        report = analyze_extraction_quality(text, "docx", 1, links)
        return text, report

    if ext in {"txt", "md"}:
        text = raw.decode("utf-8", errors="replace").strip()
        report = analyze_extraction_quality(text, ext, 1, links)
        return text, report

    raise ValueError(f"Unsupported format: .{ext}. Please upload PDF, DOCX, TXT, or MD.")
