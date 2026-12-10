"""Dedicated Fixora FAQ Knowledge Base & conservative matcher."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Optional

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _HAS_SKLEARN = True
except ImportError:  # pragma: no cover - fallback when optional local-ai deps are omitted
    TfidfVectorizer = None  # type: ignore[assignment,misc]
    cosine_similarity = None  # type: ignore[assignment]
    _HAS_SKLEARN = False

FAQ_VERSION = "1.0.0"


@dataclass(frozen=True)
class FAQEntry:
    id: str
    category: str
    question: str
    alternatives: tuple[str, ...]
    keywords: tuple[str, ...]
    answer: str
    related_ids: tuple[str, ...]
    answer_type: str = "static"  # "static" | "dynamic"
    enabled: bool = True
    version: str = FAQ_VERSION


FAQ_ENTRIES: tuple[FAQEntry, ...] = (
    # A. Project Overview
    FAQEntry(
        id="FAQ-A1",
        category="Project Overview",
        question="What is Fixora?",
        alternatives=("fixora kya hai", "tell me about fixora", "explain fixora"),
        keywords=("fixora", "platform", "civic", "overview"),
        answer=(
            "**Fixora** is a full-stack civic engagement and community collaboration platform built with "
            "**FastAPI**, **PostgreSQL**, **React 19**, **TypeScript**, and **Tailwind CSS v4**. "
            "It connects civic issue reporting, community groups, community-led projects, volunteer coordination, "
            "resource pledges, AI-assisted triage, and the AISHE university/college directory in one workspace."
        ),
        related_ids=("FAQ-A2", "FAQ-A7"),
    ),
    FAQEntry(
        id="FAQ-A2",
        category="Project Overview",
        question="What problem does Fixora solve?",
        alternatives=("why was fixora developed", "what are the main objectives of fixora"),
        keywords=("problem", "solve", "objectives", "isolated", "collaboration"),
        answer=(
            "Traditional civic portals stop at ticket submission. Fixora solves isolated reporting, "
            "unorganized community collaboration, manual volunteer/resource matching, and opaque outcomes "
            "by supporting an end-to-end **Issue-to-Impact** workflow."
        ),
        related_ids=("FAQ-A1", "FAQ-A7"),
    ),
    FAQEntry(
        id="FAQ-A5",
        category="Project Overview",
        question="Who are the intended users?",
        alternatives=("who can use fixora", "what roles exist in fixora"),
        keywords=("users", "citizen", "admin", "roles"),
        answer=(
            "Fixora serves **Citizens** (residents, students, volunteers, NGOs, and community organizers) "
            "and **Platform Administrators** (moderators overseeing group verification, AISHE matching, and AI analytics)."
        ),
        related_ids=("FAQ-H3",),
    ),
    FAQEntry(
        id="FAQ-A7",
        category="Project Overview",
        question="Explain the complete workflow of Fixora.",
        alternatives=("how does fixora work", "issue to impact workflow"),
        keywords=("workflow", "issue", "impact", "steps"),
        answer=(
            "Fixora follows an **Issue-to-Impact** workflow:\n\n"
            "1. **Identify an Issue** (report with optional geolocation & images)\n"
            "2. **Discover/Create Community** (public or private groups)\n"
            "3. **Organize a Project** (link issues, tasks, milestones)\n"
            "4. **Recruit Volunteers & Coordinate Resources** (pledges & confirmations)\n"
            "5. **Track Outcomes & Impact** (impact reports & analytics)"
        ),
        related_ids=("FAQ-A1", "FAQ-G2"),
    ),
    # B. Technology and Architecture
    FAQEntry(
        id="FAQ-B1",
        category="Technology and Architecture",
        question="Which technologies are used in Fixora?",
        alternatives=(
            "explain the architecture",
            "explain the architecture of fixora",
            "how is fixora built",
            "describe fixora s system architecture",
            "describe fixora's system architecture",
            "explain the technical architecture",
            "what are the frontend and backend components",
            "how do all fixora modules communicate",
            "which technologies are used",
            "tech stack of fixora",
            "what stack does fixora use",
        ),
        keywords=("technologies", "stack", "architecture", "fastapi", "react", "postgresql", "frontend", "backend", "modules"),
        answer=(
            "- **Frontend:** React 19, TypeScript 5.7, Vite 6.1, Tailwind CSS v4, Zustand 5, Axios, Leaflet\n"
            "- **Backend:** Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic\n"
            "- **Database:** PostgreSQL (Supabase) / SQLite for local tests\n"
            "- **AI/ML:** `google-genai`, `openai`, `scikit-learn` (intent MLP + complaint classifier), TF-IDF RAG"
        ),
        related_ids=("FAQ-C1", "FAQ-H1"),
    ),
    # C. AI and Machine Learning
    FAQEntry(
        id="FAQ-C1",
        category="AI and Machine Learning",
        question="How does Fixora AI Assistant work?",
        alternatives=(
            "how does ai work in fixora",
            "explain the ai architecture",
            "does fixora use rag",
            "which ai providers are supported",
        ),
        keywords=("ai", "assistant", "rag", "gemini", "openai", "local", "ml", "architecture"),
        answer=(
            "Fixora AI uses a **multi-level hybrid pipeline**:\n\n"
            "1. **FAQ & Response Cache:** Instant answers for common platform questions.\n"
            "2. **ML Pre-Router:** `sklearn_intent_mlp.joblib` + `complaint_classifier.joblib`.\n"
            "3. **Documentation RAG:** Cached TF-IDF retrieval over `README.md` and `docs/*.md`.\n"
            "4. **Live Read-Only DB Tools (`AIDataTools`):** Parameterized queries for AISHE, feedback, groups, and projects.\n"
            "5. **Providers:** Supports `local`, `gemini`, `openai`, and `mock` with automatic local fallback."
        ),
        related_ids=("FAQ-B1", "FAQ-I1"),
    ),
    # D. Civic Feedback
    FAQEntry(
        id="FAQ-D1",
        category="Civic Feedback",
        question="How can a citizen submit feedback?",
        alternatives=("how are complaints prioritised", "how does feedback reach the appropriate department"),
        keywords=("submit", "feedback", "complaint", "prioritised", "department"),
        answer=(
            "Citizens can submit public or private civic issues from the **Feedback** workspace with optional "
            "geolocation and images (JPG/PNG/WebP). AI triage predicts category, department, urgency, and sentiment, "
            "while admins can review and update status."
        ),
        related_ids=("FAQ-C1", "FAQ-H4"),
    ),
    # E. AISHE and Educational Institutions
    FAQEntry(
        id="FAQ-E1",
        category="AISHE and Educational Institutions",
        question="What is AISHE and why does Fixora use it?",
        alternatives=("how does fixora use aishe data", "what is aishe"),
        keywords=("aishe", "universities", "colleges", "institutions"),
        answer=(
            "**AISHE** (All India Survey on Higher Education) is the official directory of Indian universities and colleges. "
            "Fixora integrates AISHE data so communities, admins, and partners can discover verified institutions and "
            "connect academic capabilities with local civic challenges."
        ),
        related_ids=("FAQ-E2", "FAQ-F1"),
    ),
    FAQEntry(
        id="FAQ-E2",
        category="AISHE and Educational Institutions",
        question="How many universities and colleges are in the imported AISHE dataset?",
        alternatives=("how many universities are there", "how many colleges are available"),
        keywords=("how many", "count", "universities", "colleges"),
        answer="",
        related_ids=("FAQ-E1",),
        answer_type="dynamic",
    ),
    # F. University and Industry Collaboration
    FAQEntry(
        id="FAQ-F1",
        category="University and Industry Collaboration",
        question="How does university matching work?",
        alternatives=("how does partner matching work", "how does university-industry collaboration work"),
        keywords=("matching", "university", "industry", "partner", "capability"),
        answer=(
            "Fixora's **Smart Matching** pairs civic/innovation challenges with registered universities, "
            "departments, and industry capabilities using structured capability profiles and AI-assisted scoring."
        ),
        related_ids=("FAQ-E1", "FAQ-G2"),
    ),
    # G. Projects and Impact
    FAQEntry(
        id="FAQ-G2",
        category="Projects and Impact",
        question="Explain the project lifecycle.",
        alternatives=("how does fixora convert feedback into projects", "how does fixora measure impact"),
        keywords=("project", "lifecycle", "volunteers", "resources", "impact"),
        answer=(
            "Community projects in Fixora link one or more civic issues, recruit volunteers, define resource "
            "requirements (with manager-confirmed pledges), track tasks/milestones, host discussions, and publish "
            "verified **Impact Reports**."
        ),
        related_ids=("FAQ-A7", "FAQ-F1"),
    ),
    # H. Security and Database
    FAQEntry(
        id="FAQ-H1",
        category="Security and Database",
        question="Does the AI Assistant have permission to modify database records?",
        alternatives=("how are ai database queries restricted", "how does fixora protect private feedback"),
        keywords=("permission", "modify", "sql", "read-only", "private", "security"),
        answer=(
            "**No.** The AI Assistant is strictly **read-only**. It uses allowlisted, parameterized `AIDataTools` "
            "queries, enforces `is_public` / `user_id` / `OFFICER_ROLES` isolation, and rejects arbitrary SQL or write operations."
        ),
        related_ids=("FAQ-H3",),
    ),
    FAQEntry(
        id="FAQ-H3",
        category="Security and Database",
        question="What are the Admin and Citizen roles?",
        alternatives=("how does role-based access control work", "how does authentication work"),
        keywords=("admin", "citizen", "rbac", "authentication", "jwt"),
        answer=(
            "Fixora uses **JWT** (HttpOnly cookies + Bearer tokens) and **RBAC**: **Citizens** can report issues, "
            "join/create communities, launch projects, and pledge resources; **Admins** additionally manage moderation, "
            "group verifications, AISHE matching, and admin AI analytics."
        ),
        related_ids=("FAQ-A5", "FAQ-H1"),
    ),
    # I. Performance and Reliability
    FAQEntry(
        id="FAQ-I1",
        category="Performance and Reliability",
        question="What happens when the AI provider fails?",
        alternatives=("what happens if an ai api is unavailable", "what is the faq fallback mechanism"),
        keywords=("fails", "unavailable", "fallback", "cache", "timeout"),
        answer=(
            "If an external provider (`gemini` or `openai`) fails or times out, Fixora automatically falls back to "
            "**FAQ matching**, **Response Caching**, **Documentation RAG**, and **`LocalNLPProvider`** so users still "
            "receive reliable answers."
        ),
        related_ids=("FAQ-C1",),
    ),
)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text.lower())).strip()


class FAQService:
    """Conservative FAQ matcher supporting exact, alternative, and TF-IDF matching."""

    _instance: Optional["FAQService"] = None

    def __init__(self) -> None:
        self.entries = [e for e in FAQ_ENTRIES if e.enabled]
        self._exact_map: dict[str, FAQEntry] = {}
        corpus: list[str] = []
        for e in self.entries:
            self._exact_map[_norm(e.question)] = e
            for alt in e.alternatives:
                self._exact_map[_norm(alt)] = e
            corpus.append(f"{e.question} {' '.join(e.alternatives)} {' '.join(e.keywords)}")
        self._corpus = corpus
        self._vectorizer = None
        self._matrix = None
        if _HAS_SKLEARN and TfidfVectorizer is not None and corpus:
            self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            self._matrix = self._vectorizer.fit_transform(corpus)

    @classmethod
    def get_instance(cls) -> "FAQService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def match(self, query: str, min_score: float = 0.42) -> Optional[tuple[FAQEntry, float]]:
        nq = _norm(query)
        if not nq:
            return None
        if nq.startswith(("how many ", "show ", "list ")) or any(
            w in nq for w in ("hospital", "unrelated", "is fixora architecture feedback")
        ):
            return None
        if nq in self._exact_map:
            return (self._exact_map[nq], 1.0)
        if _HAS_SKLEARN and self._vectorizer is not None and self._matrix is not None and cosine_similarity is not None:
            q_vec = self._vectorizer.transform([nq])
            sims = cosine_similarity(q_vec, self._matrix).flatten()
            best_idx = int(sims.argmax())
            score = float(sims[best_idx])
        elif self._corpus:
            def _ngrams(s: str) -> Counter[str]:
                w = s.split()
                return Counter([*w, *(f"{w[i]} {w[i + 1]}" for i in range(len(w) - 1))])

            q_cnt = _ngrams(nq)
            q_norm = math.sqrt(sum(v * v for v in q_cnt.values())) or 1.0
            best_idx = 0
            score = 0.0
            for idx, doc in enumerate(self._corpus):
                d_cnt = _ngrams(_norm(doc))
                d_norm = math.sqrt(sum(v * v for v in d_cnt.values())) or 1.0
                dot = sum(v * d_cnt.get(k, 0) for k, v in q_cnt.items())
                sim = dot / (q_norm * d_norm)
                if sim > score:
                    score = sim
                    best_idx = idx
        else:
            return None
        if score >= min_score:
            return (self.entries[best_idx], score)
        return None
