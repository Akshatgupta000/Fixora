# Fixora AI — Dedicated FAQ Knowledge Base & Fallback Report

## 1. Architecture Implemented
- **FAQ Knowledge Base ([faq_service.py](file:///D:/Capstone/Fixora/backend/app/services/faq_service.py)):**
  - `14` structured `FAQEntry` records covering all 9 categories (Project Overview, Technology & Architecture, AI & ML, Civic Feedback, AISHE, University-Industry Collaboration, Projects & Impact, Security & Database, Performance & Reliability).
  - Supports exact matching, alternative phrasings (including Hinglish), and conservative TF-IDF similarity (`min_score = 0.45`).
  - Dynamic questions (e.g., AISHE university/college counts) are marked `answer_type = "dynamic"` so they bypass static FAQ responses and route to live `AIDataTools`.
- **Multi-Level Pipeline ([chat_service.py](file:///D:/Capstone/Fixora/backend/app/services/chat_service.py)):**
  - **Level 1:** Static FAQ match (0 external LLM calls, 0 unnecessary DB context queries).
  - **Level 2:** Two-layer `AIResponseCache` (exact + semantic).
  - **Level 3–4:** Live `AIDataTools` / `DocRAGService` / `LocalNLPProvider`.

## 2. Test Results
- `FAQ_TESTS_PASSED entries=14`: Verified exact/alternative/Hinglish matching, OOD rejection (`"What is the capital of France?"` → `None`), and dynamic AISHE routing (`answer_type == "dynamic"`).

## 3. Exact Files Modified / Added
- `D:\Capstone\Fixora\backend\app\services\faq_service.py` *(new)*
- `D:\Capstone\Fixora\backend\app\services\chat_service.py` *(modified)*
