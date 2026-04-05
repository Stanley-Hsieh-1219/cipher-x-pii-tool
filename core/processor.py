# core/processor.py
# Task 4 & 5: PDF Redaction Engine + Docx Replacement Engine

import io
import re
import logging
import os
from typing import List, Tuple, Optional
from pathlib import Path

from core.scanner import PIIEntity, apply_masks_to_text

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Font Configuration
# ─────────────────────────────────────────────

FONT_NAME = "NotoSansTC"
ASSETS_DIR = Path(__file__).parent.parent / "assets"
FONT_PATH = ASSETS_DIR / "NotoSansTC-Regular.ttf"


# Windows system font fallback paths for CJK
WINDOWS_CJK_FONTS = [
    r"C:\Windows\Fonts\msjh.ttc",        # Microsoft JhengHei (Traditional Chinese)
    r"C:\Windows\Fonts\msjhbd.ttc",
    r"C:\Windows\Fonts\mingliu.ttc",     # MingLiU
    r"C:\Windows\Fonts\kaiu.ttf",        # DFKai-SB
    r"C:\Windows\Fonts\simsun.ttc",      # SimSun
    r"C:\Windows\Fonts\msgothic.ttc",    # MS Gothic
]


def _get_font_path() -> Optional[str]:
    """Return best available CJK-capable font path."""
    # 1. Prefer bundled Noto Sans TC
    if FONT_PATH.exists():
        return str(FONT_PATH)
    # 2. Try Windows system CJK fonts
    for path in WINDOWS_CJK_FONTS:
        if os.path.exists(path):
            logger.info(f"Using system font: {path}")
            return path
    logger.warning("No CJK font found. Chinese characters may not render in PDF output.")
    return None


# ─────────────────────────────────────────────
# PDF Processor (PyMuPDF / fitz)
# ─────────────────────────────────────────────

class PDFProcessor:
    """
    Task 4: Uses PyMuPDF redaction annotations to replace PII text
    while preserving images, layout, and producing text-selectable output.
    """

    def process(self, pdf_bytes: bytes, entities: List[PIIEntity]) -> bytes:
        """
        Apply PII redaction to a PDF and return new PDF bytes.
        Steps:
          1. Find all text occurrences of each enabled PII entity.
          2. Add redaction annotations over them.
          3. Apply redactions (removes original text pixels).
          4. Draw masked text in the redacted area.
        """
        import fitz  # PyMuPDF

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        font_path = _get_font_path()

        # Register custom font if available
        if font_path:
            try:
                # We'll use the font on each page as needed
                pass
            except Exception as e:
                logger.warning(f"Font registration error: {e}")

        enabled_entities = [e for e in entities if e.enabled]

        for page in doc:
            page_no = page.number
            page_height = page.rect.height

            for entity in enabled_entities:
                original_text = entity.text
                mask_text = entity.effective_mask

                # Search for all occurrences of the PII text on the page
                areas = page.search_for(original_text, quads=False)
                if not areas:
                    continue

                for rect in areas:
                    # Step 1: Add redaction annotation (black fill to erase original)
                    page.add_redact_annot(
                        quad=rect,
                        text="",       # We'll draw text manually after applying
                        fill=(0, 0, 0) # Fill with page background (update if needed)
                    )

            # Step 2: Apply all redactions (removes original text from page)
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)

            # Step 3: Re-draw masked text in the redacted locations
            for entity in enabled_entities:
                original_text = entity.text
                mask_text = entity.effective_mask

                # Search again – after redaction, text is gone, but rect positions remain
                # We stored rects before, so we need to search before redaction.
                # Fix: Use a two-pass approach per entity below.

        # Two-pass approach: collect rects BEFORE redacting, draw text AFTER
        doc2 = fitz.open(stream=pdf_bytes, filetype="pdf")
        doc3 = fitz.open()

        for page_idx in range(len(doc2)):
            src_page = doc2[page_idx]
            # Collect (entity, rects) pairs per page
            redaction_plan: List[Tuple[PIIEntity, List]] = []
            for entity in enabled_entities:
                rects = src_page.search_for(entity.text, quads=False)
                if rects:
                    redaction_plan.append((entity, rects))

            # Add redaction annotations
            for entity, rects in redaction_plan:
                for rect in rects:
                    src_page.add_redact_annot(rect, text="", fill=(0.067, 0.067, 0.090))

            # Apply redactions
            src_page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)

            # Now draw masked text over old locations
            for entity, rects in redaction_plan:
                mask_text = entity.effective_mask
                for rect in rects:
                    # Determine approximate font size from rect height
                    font_size = max(7.0, min(rect.height * 0.75, 14.0))

                    try:
                        if font_path:
                            src_page.insert_font(fontname=FONT_NAME, fontfile=font_path)
                            src_page.insert_text(
                                point=fitz.Point(rect.x0, rect.y1 - 1),
                                text=mask_text,
                                fontname=FONT_NAME,
                                fontsize=font_size,
                                color=(0.0, 0.95, 1.0),   # Neon cyan for masked text
                            )
                        else:
                            src_page.insert_text(
                                point=fitz.Point(rect.x0, rect.y1 - 1),
                                text=mask_text,
                                fontname="helv",
                                fontsize=font_size,
                                color=(0.0, 0.95, 1.0),
                            )
                    except Exception as e:
                        logger.warning(f"Text insertion error on page {page_idx}: {e}")

        output = io.BytesIO()
        doc2.save(output, garbage=4, deflate=True)
        doc2.close()
        doc.close()
        return output.getvalue()


# ─────────────────────────────────────────────
# DOCX Processor (python-docx)
# ─────────────────────────────────────────────

class DocxProcessor:
    """
    Task 5: Iterates through paragraphs and tables in a .docx file
    to replace PII text with masked versions.
    """

    def process(self, docx_bytes: bytes, entities: List[PIIEntity]) -> bytes:
        """
        Replace PII in all paragraphs and table cells.
        Returns new docx bytes.
        """
        from docx import Document
        from docx.oxml.ns import qn
        import copy

        doc = Document(io.BytesIO(docx_bytes))
        enabled_entities = [e for e in entities if e.enabled]

        # Sort by length descending to avoid partial matches
        enabled_entities.sort(key=lambda e: len(e.text), reverse=True)

        def replace_in_paragraph(para):
            """Replace PII in all runs of a paragraph."""
            full_text = "".join(run.text for run in para.runs)
            new_text = full_text
            for entity in enabled_entities:
                new_text = new_text.replace(entity.text, entity.effective_mask)

            if new_text != full_text:
                # Clear all runs and set text in first run
                if para.runs:
                    # Preserve formatting of first run
                    first_run = para.runs[0]
                    first_run.text = new_text
                    # Clear remaining runs
                    for run in para.runs[1:]:
                        run.text = ""
                else:
                    para.text = new_text

        # Process main body paragraphs
        for para in doc.paragraphs:
            replace_in_paragraph(para)

        # Process tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        replace_in_paragraph(para)

        # Process headers and footers
        for section in doc.sections:
            for header in [section.header, section.first_page_header, section.even_page_header]:
                if header:
                    for para in header.paragraphs:
                        replace_in_paragraph(para)
            for footer in [section.footer, section.first_page_footer, section.even_page_footer]:
                if footer:
                    for para in footer.paragraphs:
                        replace_in_paragraph(para)

        output = io.BytesIO()
        doc.save(output)
        return output.getvalue()


# ─────────────────────────────────────────────
# Text Extraction Helpers
# ─────────────────────────────────────────────

def extract_pdf_text_blocks(pdf_bytes: bytes) -> List[dict]:
    """Extract all text blocks from PDF for scanning."""
    import fitz
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    blocks = []
    for page in doc:
        text = page.get_text("text")
        if text.strip():
            blocks.append({"text": text, "page": page.number})
    doc.close()
    return blocks


def extract_docx_paragraphs(docx_bytes: bytes) -> List[dict]:
    """Extract all paragraphs from DOCX for scanning."""
    from docx import Document
    doc = Document(io.BytesIO(docx_bytes))
    paragraphs = []
    for idx, para in enumerate(doc.paragraphs):
        if para.text.strip():
            paragraphs.append({"text": para.text, "para_idx": idx})
    # Also extract table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if para.text.strip():
                        paragraphs.append({"text": para.text, "para_idx": -1})
    return paragraphs
