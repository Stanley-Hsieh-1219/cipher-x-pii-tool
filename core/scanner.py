# core/scanner.py
# Task 2: Scanner Logic - NER & RegEx pipeline for 4 PII types

import re
import logging
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Data Structures
# ─────────────────────────────────────────────

@dataclass
class PIIEntity:
    """Represents a single detected PII entity."""
    entity_id: str          # Unique ID for UI tracking
    text: str               # Original text
    label: str              # PII type: NAME / ID_NUMBER / ADDRESS / COMPANY
    masked: str             # Pre-computed masked version
    enabled: bool = True    # User can toggle off
    custom_mask: str = ""   # User-overridden mask text
    page: int = 0           # Page number (PDF only)
    para_idx: int = -1      # Paragraph index (Docx only)

    @property
    def effective_mask(self) -> str:
        """Return custom mask if set, otherwise default masked text."""
        return self.custom_mask if self.custom_mask else self.masked


# ─────────────────────────────────────────────
# Masking Rules (STRICT per spec)
# ─────────────────────────────────────────────

def mask_id_number(text: str) -> str:
    """
    ID Number: Keep first 3 and last 3 chars, middle masked with '○'.
    e.g., A123456789 → A12○○○○789
    """
    text = text.strip()
    if len(text) <= 6:
        return text[0] + "○" * (len(text) - 1) if len(text) > 1 else text
    keep_start = text[:3]
    keep_end = text[-3:]
    mid_len = len(text) - 6
    return keep_start + "○" * mid_len + keep_end


def mask_name(text: str) -> str:
    """
    Name masking rules:
    - 2 chars: First + ○       (e.g., 陳○)
    - 3 chars: First + ○ + Last (e.g., 陳○天)
    - 4 chars: First + ○○ + Last (e.g., 歐陽○○華)
    - 5+ chars: First + ○...○ + Last
    """
    text = text.strip()
    n = len(text)
    if n <= 1:
        return text
    if n == 2:
        return text[0] + "○"
    if n == 3:
        return text[0] + "○" + text[-1]
    if n >= 4:
        return text[0] + "○" * (n - 2) + text[-1]
    return text


def mask_address(text: str) -> str:
    """
    Address: Keep County + District (first 6 chars typical), mask rest with ○.
    e.g., 台北市大安區和平東路一段100號 → 台北市大安區○○○○○○
    """
    text = text.strip()
    # Detect county (縣/市) and district (區/鄉/鎮/市)
    county_match = re.search(r'^(.{2,4}[縣市])(.{2,4}[區鄉鎮市])', text)
    if county_match:
        keep = county_match.group(0)
        remainder = text[len(keep):]
        return keep + "○" * max(len(remainder), 3)
    # Fallback: keep first 6 chars
    keep = text[:6]
    remainder = text[6:]
    return keep + "○" * max(len(remainder), 3)


def mask_company(text: str) -> str:
    """
    Company Name: Keep First and Last char, middle all masked with ○.
    e.g., 天龍科技公司 → 天○○○○司
    """
    text = text.strip()
    if len(text) <= 2:
        return text
    return text[0] + "○" * (len(text) - 2) + text[-1]


MASK_FUNCTIONS = {
    "ID_NUMBER": mask_id_number,
    "NAME": mask_name,
    "ADDRESS": mask_address,
    "COMPANY": mask_company,
}


# ─────────────────────────────────────────────
# RegEx Patterns
# ─────────────────────────────────────────────

# Taiwan ID / Resident Certificate numbers
ID_PATTERN = re.compile(
    r'\b[A-Z][1-2]\d{8}\b'           # 身分證字號 (e.g., A123456789)
    r'|'
    r'\b[A-Z]{2}\d{8}\b'             # 居留證 (e.g., AB12345678)
    r'|'
    r'\b[A-Z]\d{9}\b'                # 舊式 10 位
)

# Taiwan phone numbers
PHONE_PATTERN = re.compile(
    r'(?<!\d)'
    r'(?:0\d{1,2}[-\s]?\d{3,4}[-\s]?\d{4})'  # 09xx-xxx-xxxx or 02-xxxx-xxxx
    r'(?!\d)'
)

# Taiwan addresses
ADDRESS_PATTERN = re.compile(
    r'[^\s，。、；\n]{2,6}[縣市][^\s，。、；\n]{2,6}[區鄉鎮市][^\s，。、；\n]{4,40}',
    re.UNICODE
)

# Company name patterns (common suffixes)
COMPANY_PATTERN = re.compile(
    r'[\u4e00-\u9fff]{2,10}(?:股份有限公司|有限公司|股份公司|集團|企業|科技|工業|貿易|實業|投資|顧問|事務所|診所)',
    re.UNICODE
)

# Chinese name patterns (Surname list based)
CHINESE_SURNAME_SET = set([
    "李","王","張","劉","陳","楊","黃","趙","吳","周","徐","孫","馬","胡","朱","郭","何","高","林","羅",
    "鄭","梁","謝","宋","唐","許","韓","馮","鄧","曹","彭","曾","蕭","田","董","袁","潘","于","蔣","蔡",
    "余","杜","葉","程","蘇","魏","呂","丁","任","沈","姚","盧","薛","傅","江","鐘","葛","嚴","歐陽","司馬",
    "上官","夏侯","諸葛","東方","赫連","皇甫","尉遲","公孫","宇文","澹台","公羊","軒轅",
])

CN_NAME_PATTERN = re.compile(
    r'(?:' + '|'.join(sorted(CHINESE_SURNAME_SET, key=len, reverse=True)) + r')'
    r'[\u4e00-\u9fff]{1,3}',
    re.UNICODE
)


# ─────────────────────────────────────────────
# Main Scanner
# ─────────────────────────────────────────────

class PIIScanner:
    """
    Scans text for PII using RegEx patterns.
    Optionally uses spaCy NER for additional entity detection.
    """

    def __init__(self, use_spacy: bool = True):
        self.nlp = None
        if use_spacy:
            self._load_spacy()
        self._entity_counter = 0

    def _load_spacy(self):
        """Attempt to load spaCy Chinese NLP model."""
        try:
            import spacy
            self.nlp = spacy.load("zh_core_web_sm")
            logger.info("spaCy zh_core_web_sm loaded successfully.")
        except Exception as e:
            logger.warning(f"spaCy model not available: {e}. Falling back to RegEx only.")
            self.nlp = None

    def _new_id(self, label: str) -> str:
        self._entity_counter += 1
        return f"{label}_{self._entity_counter:04d}"

    def scan_text(self, text: str, page: int = 0, para_idx: int = -1) -> List[PIIEntity]:
        """
        Scan a text block and return all detected PII entities.
        Deduplication is applied (same text+label only once).
        """
        entities: List[PIIEntity] = []
        seen: set = set()  # (text, label) dedup

        def add_entity(raw: str, label: str):
            key = (raw.strip(), label)
            if key in seen:
                return
            seen.add(key)
            mask_fn = MASK_FUNCTIONS.get(label, lambda x: x)
            entities.append(PIIEntity(
                entity_id=self._new_id(label),
                text=raw.strip(),
                label=label,
                masked=mask_fn(raw.strip()),
                page=page,
                para_idx=para_idx,
            ))

        # --- RegEx scans ---
        for m in ID_PATTERN.finditer(text):
            add_entity(m.group(), "ID_NUMBER")

        for m in ADDRESS_PATTERN.finditer(text):
            add_entity(m.group(), "ADDRESS")

        for m in COMPANY_PATTERN.finditer(text):
            add_entity(m.group(), "COMPANY")

        for m in CN_NAME_PATTERN.finditer(text):
            add_entity(m.group(), "NAME")

        # --- spaCy NER ---
        if self.nlp and len(text.strip()) > 0:
            try:
                doc = self.nlp(text[:10000])  # Limit to avoid memory issues
                for ent in doc.ents:
                    if ent.label_ == "PERSON":
                        add_entity(ent.text, "NAME")
                    elif ent.label_ in ("GPE", "LOC"):
                        if any(x in ent.text for x in ["縣", "市", "區", "鄉", "鎮", "路", "街", "巷", "號"]):
                            add_entity(ent.text, "ADDRESS")
                    elif ent.label_ == "ORG":
                        add_entity(ent.text, "COMPANY")
            except Exception as e:
                logger.warning(f"spaCy NER error: {e}")

        return entities

    def scan_pdf_text(self, text_blocks: List[dict]) -> List[PIIEntity]:
        """
        Scan a list of PDF text blocks: [{'text': str, 'page': int}]
        """
        all_entities: List[PIIEntity] = []
        for block in text_blocks:
            found = self.scan_text(block["text"], page=block.get("page", 0))
            all_entities.extend(found)
        return self._deduplicate(all_entities)

    def scan_docx_paragraphs(self, paragraphs: List[dict]) -> List[PIIEntity]:
        """
        Scan docx paragraphs: [{'text': str, 'para_idx': int}]
        """
        all_entities: List[PIIEntity] = []
        for p in paragraphs:
            found = self.scan_text(p["text"], para_idx=p.get("para_idx", -1))
            all_entities.extend(found)
        return self._deduplicate(all_entities)

    @staticmethod
    def _deduplicate(entities: List[PIIEntity]) -> List[PIIEntity]:
        """Remove duplicate (text, label) pairs, keeping first occurrence."""
        seen = set()
        unique = []
        for e in entities:
            key = (e.text, e.label)
            if key not in seen:
                seen.add(key)
                unique.append(e)
        return unique


# ─────────────────────────────────────────────
# Utility: Apply masks to a text string
# ─────────────────────────────────────────────

def apply_masks_to_text(text: str, entities: List[PIIEntity]) -> str:
    """
    Replace all enabled PII entities in `text` with their effective masks.
    Sorted by length (longest first) to avoid partial overlaps.
    """
    enabled = [e for e in entities if e.enabled]
    enabled.sort(key=lambda e: len(e.text), reverse=True)
    for entity in enabled:
        text = text.replace(entity.text, entity.effective_mask)
    return text
