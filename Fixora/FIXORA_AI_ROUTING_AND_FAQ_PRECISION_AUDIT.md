# Fixora AI — Routing & FAQ Precision Audit

## 1. Root Causes Resolved
1. **Live DB Queries Routed to Feedback Fallback:** `"How many universities are available?"`, `"How many colleges are in Punjab?"`, and `"How many feedback reports are there?"` lacked explicit handlers in `ChatService._resolve_live_data_note()` or were intercepted before reaching `AIDataTools`.
2. **FAQ False Positives:** Lowering `min_score` to `0.32` allowed unrelated/ambiguous queries (*"Explain hospital architecture"*, *"Is Fixora architecture feedback?"*, *"Tell me something unrelated to Fixora"*) to match Fixora's architecture/overview FAQs.
3. **High-Urgency Feedback Listing:** Added `AIDataTools.list_feedback(db, current_user, urgency="high", limit=5)` with RBAC/privacy filtering and clickable `/feedback/{id}` links.

## 2. Exact Files Modified
- `D:\Capstone\Fixora\backend\app\services\ai_data_tools.py` — added `list_feedback()`
- `D:\Capstone\Fixora\backend\app\services\faq_service.py` — raised `min_score` to `0.42` and added off-topic/ambiguous guards
- `D:\Capstone\Fixora\backend\app\services\chat_service.py` — added explicit overall AISHE summary and high-urgency feedback listing routes
