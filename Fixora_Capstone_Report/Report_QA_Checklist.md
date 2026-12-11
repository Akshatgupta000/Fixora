# Fixora Capstone Report — Final QA Checklist

| QA Item | Verification Result | Notes |
|---|---|---|
| **1. All Required Chapters Present** | **PASS** | Preliminary pages (10 sections) + Chapters 1–12 all present and complete. |
| **2. No Empty or Superficial Chapters** | **PASS** | Inspected all 48 rendered PDF pages; 0 blank pages, every chapter contains substantive technical content. |
| **3. Paper & Margins (LPU Guidelines)** | **PASS** | A4 (`11906 x 16838` twips), Top 1", Bottom 1", Left 1.5", Right 1". |
| **4. Typography & Heading Styles** | **PASS** | Times New Roman throughout; body 12pt 1.5 spacing; H1 16pt Bold UPPERCASE centered on fresh page; H2 12pt Bold Title Case; H3 12pt Bold Sentence case. |
| **5. Page Numbering & Section Breaks** | **PASS** | Cover/Inner Title unnumbered; Preliminary pages lowercase Roman (`i`–`viii`); Main report Arabic (`1`–`38`) with page `1` hidden on Chapter 1 first page via `w:titlePg`. |
| **6. Table of Contents, LOF & LOT** | **PASS** | Word TOC field + verified exact page numbers extracted from rendered PDF across 2 build passes. |
| **7. Diagrams Quality & Captions** | **PASS** | 10 high-res (300 DPI) diagrams in `Fixora_Diagrams/`, centered with 10pt captions below; arrow routing verified visually. |
| **8. Screenshots Integration** | **PASS** | 7 unique genuine screenshots in `Fixora_Report_Assets/` (exact duplicate `82f5ae1d` deduplicated), unstretched, 10pt captions below. |
| **9. Tables Formatting & Captions** | **PASS** | Centered tables with 10pt bold captions above, repeating header rows (`w:tblHeader`), and `w:cantSplit`. |
| **10. Technical & Testing Honesty** | **PASS** | No fabricated features, signatures, or test results; clearly distinguishes implemented vs. planned roles and prior vs. unexecuted test runs. |
| **11. Source Code Isolation** | **PASS** | Original Fixora source code untouched; all deliverables isolated in `Fixora_Capstone_Report/`. |
| **12. Page Count** | **PASS** | 10 preliminary pages + 38 main report pages (48 total PDF pages), covering all 12 chapters with diagrams and screenshots. |

