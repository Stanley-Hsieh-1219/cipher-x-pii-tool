# ⚡ CIPHER-X — PII De-identification Tool

> 賽博龐克風格個人資料去識別化工具 | Cyberpunk-themed Personal Data Redaction System

![CIPHER-X](https://img.shields.io/badge/CIPHER--X-PII%20Redaction-00F2FF?style=for-the-badge&logo=streamlit)
![Python](https://img.shields.io/badge/Python-3.10+-7000FF?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-MIT-00FF88?style=for-the-badge)

---

## 功能特色 | Features

- 📤 **支援格式**：PDF、DOCX、DOC
- 🔍 **AI 偵測**：spaCy 中文 NER + RegEx 雙引擎
- 🛡️ **四大 PII 類型**：姓名、身分證號、地址、公司名稱
- ✏️ **互動審查**：可逐一開關、自訂遮罩文字
- 📥 **保留版面**：PDF 輸出維持原始圖片、排版（文字可選取）
- 🌙 **賽博龐克 UI**：Glassmorphism 暗色主題

## 遮罩規則 | Masking Rules

| 類型 | 範例輸入 | 遮罩後 |
|------|---------|-------|
| 身分證 | A123456789 | A12○○○○789 |
| 姓名 (2字) | 陳明 | 陳○ |
| 姓名 (3字) | 陳大明 | 陳○明 |
| 姓名 (4字) | 歐陽大明 | 歐○○明 |
| 地址 | 台北市大安區和平東路1號 | 台北市大安區○○○○○ |
| 公司 | 天龍科技有限公司 | 天○○○○司 |

## 本地執行 | Local Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 技術架構 | Tech Stack

- **UI**: Streamlit + Custom Cyberpunk CSS (Glassmorphism)
- **PDF**: PyMuPDF (fitz) — redaction annotations + text overlay
- **DOCX**: python-docx — paragraph/table/header traversal
- **NLP**: spaCy `zh_core_web_sm` + RegEx patterns

## 授權 | License

MIT License © 2026
