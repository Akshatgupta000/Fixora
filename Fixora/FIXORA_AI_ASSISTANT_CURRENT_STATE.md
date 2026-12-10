# Fixora AI Assistant — Current State & Technical Audit

## 1. Executive Summary
The Fixora AI Assistant is a multi-provider conversational system (`gemini`, `openai`, `local`, `mock`) backed by FastAPI (`backend/app/api/v1/chat.py`), a database-backed conversation history (`Conversation` and `Message` models), and a custom local ML pipeline (`backend/app/ml/`) built with `scikit-learn` (`TfidfVectorizer` + `LogisticRegression`, plus a 256-dim hashed n-gram `MLPClassifier`).

**Key finding:** There is **no vector database or RAG pipeline**. Context is retrieved via SQL `ILIKE` keyword matching on the `feedback` table (`ChatService._get_feedback_context`), and the local ML provider (`LocalNLPProvider`) routes queries through a 12-class intent classifier + civic complaint classifier with template-based responses.

---

## 2. Existing AI Assistant Features
- Multi-conversation management (create, list, get, soft-delete) via `/api/v1/chat/conversations`.
- Persistent user & assistant messages stored in PostgreSQL/SQLite.
- Provider abstraction (`AIProvider` in `backend/app/integrations/ai/base.py`) supporting `gemini`, `openai`, `local` (`local_nlp` / `dl`), and `mock`.
- Civic feedback context injection (counts, sentiment distribution, urgency distribution, keyword-matched feedback samples).
- Local ML intent classification (12 intents) and civic complaint classification (`CivicComplaintClassifier`).

---

## 3. Technologies and Libraries
**Actively used in code:**
- **FastAPI & SQLAlchemy 2.0:** REST API and ORM persistence.
- **Scikit-learn (`1.10.0`):** `TfidfVectorizer`, `FeatureUnion`, `LogisticRegression`, `MLPClassifier`, `LabelBinarizer`.
- **Joblib (`1.6.0`) & NumPy (`2.5.5`):** Model serialization and feature/vector operations.
- **Google GenAI (`google-genai`) & OpenAI (`openai`):** Optional external LLM providers (`GeminiProvider`, `OpenAIProvider`).

**Not used / not installed:**
- **LangChain / LlamaIndex:** Not present.
- **Vector Databases (pgvector, Pinecone, Chroma, FAISS):** Not present.
- **Sentence Transformers:** Referenced as an optional fallback in `intent_classifier.py`, but `sentence_transformers` is not installed; falls back to `hashed-ngram` (256-dim).

---

## 4. Models and Algorithms
1. **Intent Classifier (`backend/app/ml/intent_classifier.py`):**
   - Artifact: `backend/app/ml/artifacts/sklearn_intent_mlp.joblib` + `intent_meta.json`
   - Architecture: `MLPClassifier` trained on 256-dimensional `hashed-ngram` embeddings (`input_dim: 256`).
   - 12 classes: `capabilities`, `civic_guidance`, `database_summary`, `department_routing`, `farewell`, `followup`, `greeting`, `map_and_voting`, `sentiment_summary`, `smalltalk`, `submit_feedback_help`, `urgent_issues`.
2. **Civic Complaint Classifier (`backend/app/ml/complaint_model.py`):**
   - Artifact: `backend/app/ml/artifacts/complaint_classifier.joblib` + `complaint_meta.json`
   - Architecture: `FeatureUnion` (`TfidfVectorizer`) + `LogisticRegression` for routing civic complaints to categories/departments.
3. **External LLMs (when configured):**
   - `GeminiProvider` (`backend/app/integrations/ai/gemini_provider.py`)
   - `OpenAIProvider` (`backend/app/integrations/ai/openai_provider.py`)

---

## 5. Datasets and Training
- `backend/app/ml/intents.json` (5 KB): Intent training examples for the 12-class MLP.
- `backend/app/ml/data/complaints_with_replies.json` (1.9 MB): Civic complaint dataset used to train `complaint_classifier.joblib`.
- `backend/app/ml/train.py` & `backend/app/ml/seed_db.py`: Training and seeding scripts.
- No Jupyter notebooks (`.ipynb`) exist in the repository.

---

## 6. RAG and Embedding Architecture
- **RAG is NOT implemented.**
- There is no document chunking, no vector store, and no semantic similarity search over AISHE universities/colleges, groups, or projects.
- `ChatService._get_feedback_context()` performs SQL `ILIKE` keyword matching on `Feedback.title`, `Feedback.body`, `Feedback.department_assigned`, and `Feedback.location`.

---

## 7. Backend Architecture
- **Router:** `backend/app/api/v1/chat.py` (`/api/v1/chat/*`)
- **Service:** `backend/app/services/chat_service.py` (`ChatService.process_message`)
- **Token Optimization:** `backend/app/services/token_service.py` (`TokenOptimizationService`)
- **AI Factory:** `backend/app/integrations/ai/factory.py` (`get_ai_provider`)
- **Providers:** `local_provider.py`, `gemini_provider.py`, `openai_provider.py`, `mock_provider.py`

---

## 8. Frontend Architecture
- **Page:** `frontend/src/pages/Chat.tsx`
- Communicates with `/api/v1/chat/conversations` and `/api/v1/chat/conversations/{id}/messages` via Axios (`frontend/src/services/api.ts`).

---

## 9. Complete Request-to-Response Workflow
1. User sends a message from `frontend/src/pages/Chat.tsx` → `POST /api/v1/chat/conversations/{conversation_id}/messages`.
2. `chat.py:send_message` authenticates via `get_current_user`, verifies conversation ownership, and calls `ChatService.process_message()`.
3. `ChatService._get_feedback_context()` extracts keywords (`>3` chars, excluding `COMMON_STOPWORDS`) and queries `Feedback` with `ILIKE` + aggregate sentiment/urgency counts.
4. `get_ai_provider()` returns the configured provider (`AI_PROVIDER` env var: `gemini`, `openai`, `local`, or `mock`).
5. Provider generates a response:
   - `LocalNLPProvider`: runs `MLPClassifier` intent detection + `CivicComplaintClassifier` and formats a template response.
   - `GeminiProvider` / `OpenAIProvider`: sends system prompt + feedback context + recent history to the external API.
6. `ChatService` saves both user and assistant `Message` rows to the database, updates `Conversation.last_activity_at`, and returns `SendMessageResponse`.

---

## 10. Database Integration
- **Tables used by Chat:** `conversations`, `messages`, `feedback` (read-only context).
- **Tables NOT connected to Chat:** `aishe_universities`, `aishe_colleges`, `groups`, `projects`, `institutions`.

---

## 11. Conversation Memory
- All messages are persisted in the `messages` table per `conversation_id`.
- `LocalNLPProvider` does **not** use prior conversation turns to answer follow-up questions (verified in testing).

---

## 12. Existing ML Implementations
- **Implemented & connected:** `sklearn_intent_mlp.joblib` (12-class intent), `complaint_classifier.joblib` (TF-IDF + LogisticRegression), `LocalNLPProvider`.
- **Present but unused:** `SentenceTransformer` embedding path (package not installed; falls back to hashed n-grams).
- **Simulated/Mocked:** `MockAIProvider` for offline/test environments.

---

## 13. Testing Results (Controlled Run with `AI_PROVIDER=local`)
| Question | Status & Latency | Observed Behavior |
|---|---|---|
| `What is Fixora?` | `200` (103.9 ms) | Returned `capabilities` template accurately. |
| `How many universities are available?` | `200` (21.2 ms) | **Misclassified** as `sentiment_summary`; no AISHE DB access. |
| `Can you explain the civic feedback analysis process?` | `200` (34.7 ms) | **Misclassified** as a "Scattered waste" complaint (BBMP Sanitation). |
| `What did I just ask you?` | `200` (15.0 ms) | **No context retention**; returned `capabilities` template. |
| `What is the capital of France?` | `200` (18.8 ms) | **Misclassified** as `urgent_issues`; no out-of-domain fallback. |

---

## 14. Known Limitations (Top Issues)
1. **No AISHE / Groups / Projects DB access** in `ChatService` (cannot answer university/college/community questions).
2. **No RAG or semantic search** (relies on basic SQL `ILIKE` keyword matching on `feedback`).
3. **High misclassification rate in `LocalNLPProvider`** on general/explanatory/out-of-domain questions.
4. **No conversation memory in `LocalNLPProvider`** for follow-up questions.
5. **Scikit-learn version mismatch:** `.joblib` artifacts were pickled with `1.9.1`, running on `1.10.0` (`InconsistentVersionWarning`).
6. **`sentence_transformers` not installed**, forcing fallback to 256-dim hashed n-grams.
7. **No out-of-domain / low-confidence rejection** threshold in `LocalNLPProvider`.

---

## 15. Recommended Next Steps
1. Re-train or re-export `.joblib` artifacts under `scikit-learn 1.10.0` to eliminate pickle version warnings.
2. Add confidence thresholding and an explicit out-of-domain fallback in `LocalNLPProvider`.
3. Extend `ChatService` context retrieval to query `aishe_universities`, `aishe_colleges`, and `groups` when relevant.
4. For production conversational quality and follow-up memory, use `AI_PROVIDER=gemini` or `openai` with a valid API key, or implement a proper RAG pipeline.
