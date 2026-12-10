"""100% local, zero-API NLP & Deep Learning AIProvider for Fixora."""

from __future__ import annotations

import random
import re
from typing import Any

import numpy as np

from app.integrations.ai.base import AIAnalysisResult, AIProvider, ChatAIResult
from app.integrations.ai.mock_provider import MockAIProvider
from app.ml.complaint_model import CivicComplaintClassifier
from app.ml.intent_classifier import LocalIntentClassifier


class LocalNLPProvider(AIProvider):
    """Local neural intent + semantic AI provider with conversational, context-aware replies."""

    _instance_classifier: LocalIntentClassifier | None = None
    _instance_complaint_classifier: CivicComplaintClassifier | None = None

    DEPARTMENT_PROTOTYPES = {
        "Public Works": "broken road pothole streetlight sidewalk water pipe drainage infrastructure repair",
        "Parks and Recreation": "park playground bench tree grass sports field recreation",
        "Public Safety": "police fire emergency crime hazard unsafe dangerous accident",
        "Transportation": "bus transit traffic signal parking bike lane public transport",
        "Environment": "garbage trash waste recycling pollution air water litter",
    }

    def __init__(self) -> None:
        if LocalNLPProvider._instance_classifier is None:
            LocalNLPProvider._instance_classifier = LocalIntentClassifier()
        if LocalNLPProvider._instance_complaint_classifier is None:
            loaded = CivicComplaintClassifier.load()
            if loaded is None:
                loaded = CivicComplaintClassifier()
                loaded.train()
                loaded.save()
            LocalNLPProvider._instance_complaint_classifier = loaded
        self.classifier = LocalNLPProvider._instance_classifier
        self.complaint_classifier = LocalNLPProvider._instance_complaint_classifier
        self._fallback = MockAIProvider()
        self._dept_vecs: tuple[list[str], np.ndarray] | None = None

    def _get_dept_vectors(self) -> tuple[list[str], np.ndarray]:
        if self._dept_vecs is None:
            names = list(self.DEPARTMENT_PROTOTYPES.keys())
            texts = list(self.DEPARTMENT_PROTOTYPES.values())
            vecs, _ = self.classifier.embedder.encode(texts)
            self._dept_vecs = (names, vecs)
        return self._dept_vecs

    def analyze_feedback(self, title: str, body: str) -> AIAnalysisResult:
        result = self._fallback.analyze_feedback(title, body)
        full_text = f"{title}. {body}".strip()
        comp_pred = self.complaint_classifier.predict(full_text)
        if comp_pred["confidence"] >= 0.40:
            result.department = comp_pred["department"]
            result.domain = comp_pred["issue_type"]
            prio_map = {"Critical": "critical", "High": "high", "Medium": "medium"}
            mapped_urg = prio_map.get(comp_pred["priority"])
            if mapped_urg:
                result.urgency_level = mapped_urg
                result.severity = mapped_urg
            cat_tag = comp_pred["category"].lower()
            if cat_tag not in result.tags:
                result.tags = [cat_tag, *result.tags[:4]]
            result.confidence = round(max(result.confidence, comp_pred["confidence"]), 3)
            result.model_version = "local-nlp+complaint-mlp"
            result.is_fallback = False
            return result

        names, dept_vecs = self._get_dept_vectors()
        query_vec, emb_backend = self.classifier.embedder.encode([full_text])
        sims = (query_vec @ dept_vecs.T).squeeze(0)
        best_idx = int(np.argmax(sims))
        best_score = float(sims[best_idx])
        if best_score >= 0.25 and result.department == "General Services":
            result.department = names[best_idx]
            result.domain = names[best_idx]
        result.is_fallback = False
        result.model_version = f"local-nlp+{emb_backend}"
        result.confidence = round(max(result.confidence, min(0.95, 0.65 + best_score)), 3)
        return result

    @staticmethod
    def _parse_context(system_msg: str) -> dict[str, Any]:
        total = 0
        m_total = re.search(r"Total Feedback Reports:\s*(\d+)", system_msg)
        if m_total:
            total = int(m_total.group(1))

        sent = {"positive": 0, "negative": 0, "neutral": 0}
        m_sent = re.search(
            r"Sentiment Distribution:\s*(\d+)\s*positive,\s*(\d+)\s*negative,\s*(\d+)\s*neutral",
            system_msg,
        )
        if m_sent:
            sent = {
                "positive": int(m_sent.group(1)),
                "negative": int(m_sent.group(2)),
                "neutral": int(m_sent.group(3)),
            }

        urg = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        m_urg = re.search(
            r"Urgency Distribution:\s*(\d+)\s*critical,\s*(\d+)\s*high,\s*(\d+)\s*medium,\s*(\d+)\s*low",
            system_msg,
        )
        if m_urg:
            urg = {
                "critical": int(m_urg.group(1)),
                "high": int(m_urg.group(2)),
                "medium": int(m_urg.group(3)),
                "low": int(m_urg.group(4)),
            }

        samples = [line.strip() for line in system_msg.splitlines() if line.strip().startswith('- "')]
        return {"total": total, "sentiment": sent, "urgency": urg, "samples": samples}

    @staticmethod
    def _last_assistant_topic(messages: list[dict[str, str]]) -> str:
        for m in reversed(messages[:-1]):
            if m.get("role") == "assistant":
                return m.get("content", "").lower()
        return ""

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 4000,
        temperature: float = 0.7,
    ) -> ChatAIResult:
        user_msgs = [m.get("content", "").strip() for m in messages if m.get("role") == "user"]
        assistant_msgs = [m.get("content", "").strip() for m in messages if m.get("role") == "assistant"]
        user_msg = user_msgs[-1] if user_msgs else ""
        prev_user_msg = user_msgs[-2] if len(user_msgs) >= 2 else ""
        prev_assistant_msg = assistant_msgs[-1] if assistant_msgs else ""
        system_msg = ""
        for m in messages:
            if m.get("role") == "system":
                system_msg = m.get("content", "")

        pred = self.classifier.predict(user_msg or "hello")
        ctx = self._parse_context(system_msg)
        total = ctx["total"]
        sent = ctx["sentiment"]
        urg = ctx["urgency"]
        samples: list[str] = ctx["samples"]
        last_bot = self._last_assistant_topic(messages)

        intent = pred.tag

        if intent == "followup" and last_bot:
            if "map" in last_bot or "voting" in last_bot:
                intent = "map_and_voting"
            elif "department" in last_bot:
                intent = "department_routing"
            elif "submit" in last_bot:
                intent = "submit_feedback_help"
            else:
                intent = "capabilities"

        if pred.confidence < 0.45:
            intent = "conversational_fallback"

        platform_intents = {
            "greeting",
            "smalltalk",
            "capabilities",
            "map_and_voting",
            "urgent_issues",
            "sentiment_summary",
            "submit_feedback_help",
            "database_summary",
            "farewell",
        }
        lower_msg = user_msg.lower()
        prev_lower = (prev_assistant_msg + " " + prev_user_msg).lower()

        if "LIVE DATABASE RESULT:" in system_msg:
            live_block = system_msg.split("LIVE DATABASE RESULT:", 1)[1].split("\nDOCUMENTATION REFERENCE", 1)[0].strip()
            if live_block:
                return ChatAIResult(
                    content=live_block,
                    token_usage=max(12, len(live_block.split()) + len(user_msg.split())),
                    model="local-nlp (live-db)",
                )

        if "what did i" in lower_msg and "ask" in lower_msg:
            reply = (
                f'You previously asked: **"{prev_user_msg}"**'
                if prev_user_msg
                else "This is the start of our conversation—you haven't asked a previous question yet."
            )
            return ChatAIResult(
                content=reply,
                token_usage=max(10, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (memory)",
            )

        aishe_match = re.search(
            r"AISHE Directory:\s*(\d+)\s*universities,\s*(\d+)\s*colleges\s*across\s*(\d+)\s*states\s*"
            r"\(Top university state:\s*([^;]+);\s*Top college state:\s*([^)]+)\)",
            system_msg,
        )
        u_cnt, c_cnt, s_cnt, top_u_state, top_c_state = (
            aishe_match.groups() if aishe_match else ("0", "0", "0", "N/A", "N/A")
        )

        if "which state" in lower_msg and ("most" in lower_msg or "highest" in lower_msg):
            if "college" in prev_lower and "universit" not in prev_lower.split("college")[-1]:
                reply = f"Based on Fixora's AISHE directory, **{top_c_state}** has the most colleges."
            else:
                reply = f"Based on Fixora's AISHE directory, **{top_u_state}** has the most universities (and **{top_c_state}** has the most colleges)."
            return ChatAIResult(
                content=reply,
                token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (aishe-followup)",
            )

        if any(k in lower_msg for k in ("universit", "college", "aishe")):
            if "college" in lower_msg and "universit" not in lower_msg:
                reply = f"Fixora's AISHE directory currently includes **{c_cnt} colleges** across **{s_cnt} states**."
            elif "universit" in lower_msg and "college" not in lower_msg:
                reply = f"Fixora's AISHE directory currently includes **{u_cnt} universities** across **{s_cnt} states**."
            else:
                reply = (
                    f"Fixora's AISHE directory currently includes **{u_cnt} universities** and "
                    f"**{c_cnt} colleges** across **{s_cnt} states**.\n\n"
                    "You can browse and filter them on the **Universities** and **Colleges** pages."
                )
            return ChatAIResult(
                content=reply,
                token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (aishe-context)",
            )

        if any(k in lower_msg for k in ("fixora kya hai", "what is fixora")) and not any(
            t in lower_msg for t in ("architecture", "tech", "stack", "api", "database", "ai", "matching")
        ):
            reply = (
                "Fixora is a civic engagement and community collaboration platform where citizens report local issues, "
                "organize community projects, coordinate volunteers/resources, and explore the AISHE university & college directory."
            )
            return ChatAIResult(
                content=reply,
                token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (fixora-overview)",
            )

        if "explain" in lower_msg and ("analysis" in lower_msg or "feedback" in lower_msg or "prioritiz" in lower_msg or "priority" in lower_msg):
            reply = (
                "Fixora analyzes civic feedback in three steps:\n\n"
                "1. **Triage & Classification:** Predicts the issue category, department, and urgency.\n"
                "2. **Sentiment & Clustering:** Measures citizen sentiment and groups related reports.\n"
                "3. **Routing & Tracking:** Assigns the issue to the right department for resolution."
            )
            return ChatAIResult(
                content=reply,
                token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (civic-guidance)",
            )

        is_followup_ref = any(
            p in lower_msg
            for p in ("tell me more", "simplify", "second feature", "about them", "about it", "about that", "what about")
        )
        if is_followup_ref and prev_assistant_msg:
            if "second feature" in lower_msg:
                reply = (
                    "The second core feature is **Community & Project Collaboration**—citizens can form public or private groups, "
                    "link civic issues to projects, recruit volunteers, and track resource pledges."
                )
            elif "simplify" in lower_msg:
                reply = "In short: Fixora lets citizens report local issues, organize community projects, and track verified real-world impact."
            elif "universit" in prev_lower or "college" in prev_lower or "aishe" in prev_lower:
                reply = (
                    f"Fixora's AISHE directory covers **{u_cnt} universities** and **{c_cnt} colleges** across **{s_cnt} states** "
                    f"(led by **{top_u_state}** for universities and **{top_c_state}** for colleges)."
                )
            else:
                reply = (
                    "Here's a bit more detail: you can explore **Feedback** to report or upvote issues, "
                    "**Groups** to join local communities, and **Universities/Colleges** to browse the AISHE directory."
                )
            return ChatAIResult(
                content=reply,
                token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                model="local-nlp (followup)",
            )

        if intent not in platform_intents or pred.confidence < 0.65:
            comp_pred = self.complaint_classifier.predict(user_msg)
            if comp_pred["confidence"] >= 0.55:
                reply = self.complaint_classifier.format_human_reply(comp_pred)
                return ChatAIResult(
                    content=reply,
                    token_usage=max(12, len(reply.split()) + len(user_msg.split())),
                    model=f"complaint-mlp ({comp_pred['category']}:{comp_pred['confidence']:.2f})",
                )

        if "DOCUMENTATION REFERENCE" in system_msg and intent not in {"greeting", "smalltalk", "farewell"}:
            doc_block = system_msg.split("DOCUMENTATION REFERENCE", 1)[1]
            src_match = re.search(r"\[Source:\s*([^\]]+)\]\n(.+?)(?:\n---|\Z)", doc_block, re.DOTALL)
            if src_match:
                source_label = src_match.group(1).strip()
                excerpt = re.sub(r"\s+", " ", src_match.group(2)).strip()[:450]
                reply = f"{excerpt}\n\n*Source: `{source_label}`*"
                return ChatAIResult(
                    content=reply,
                    token_usage=max(15, len(reply.split()) + len(user_msg.split())),
                    model="local-nlp (doc-rag)",
                )

        if intent == "greeting":
            greetings = [
                "Hey there! Good to see you. How can I help you today?",
                "Hi! I'm Fixora's local assistant. What would you like to explore or report today?",
                "Hello! Ready whenever you are—whether you want to report an issue or check what's happening in your area.",
            ]
            lead = random.choice(greetings)
            status_note = (
                f"Right now there are **{total}** civic report(s) on the platform."
                if total > 0
                else "There aren't any reports submitted yet, so you can be the first to post one!"
            )
            reply = f"{lead}\n\n{status_note} Ask me anything about reporting an issue, using the map, or checking local trends."

        elif intent == "smalltalk":
            reply = (
                "I'm doing great, thanks for asking! I'm a local AI assistant built right into Fixora—"
                "no external cloud APIs, just local NLP helping connect citizens with the right city departments.\n\n"
                "What's on your mind today?"
            )

        elif intent == "capabilities":
            reply = (
                "I'm here to make civic reporting and tracking simple for you! Here's what we can do together:\n\n"
                "- **Report an Issue:** I can walk you through submitting a pothole, broken streetlight, garbage pickup, or safety concern.\n"
                "- **Interactive Map & Voting:** You can browse nearby reports on the **Map** and upvote the ones that matter most to your neighborhood.\n"
                "- **Smart Department Routing:** Fixora automatically detects urgency, sentiment, and the right city department.\n"
                "- **Live Insights:** Ask me anytime about urgent problems, citizen sentiment, or recent reports.\n\n"
                "Would you like to report an issue or explore one of these features?"
            )

        elif intent == "map_and_voting":
            reply = (
                "Great question! The **Interactive Map & Voting** features work together to highlight what neighborhoods care about most:\n\n"
                "- **Interactive Map:** Open **Map** in the sidebar to see pins for geolocated reports across the city. Clicking any pin shows its status, urgency, and details.\n"
                "- **Community Voting:** On any public report in **Feedback**, you can upvote (or downvote) and leave comments. High-vote issues stand out so officials can prioritize them faster.\n\n"
                "Want to know how to add your own location-pinned report?"
            )

        elif intent == "civic_guidance":
            reply = (
                "Dealing with a civic issue is easiest when it's documented clearly and routed to the right team. Here's the best approach:\n\n"
                "1. **Check if it's already reported:** Glance at **Feedback** or the **Map**—if someone already posted it, **upvote and comment** to boost its priority.\n"
                "2. **Submit a clear report:** If it's new, go to **Feedback → Submit Feedback**, describe what's happening and where, and attach a photo if you have one.\n"
                "3. **Track updates:** Fixora routes it to the right department (e.g., Public Works, Public Safety, Environment) so you can follow its status.\n\n"
                "If it's an immediate life-safety emergency, always contact local emergency services first. What kind of issue are you dealing with?"
            )

        elif intent == "urgent_issues":
            urgent_samples = [s for s in samples if "Urgency: critical" in s or "Urgency: high" in s]
            if urgent_samples:
                bullets = "\n".join(urgent_samples[:5])
                reply = (
                    f"Right now there are **{urg['critical']} critical** and **{urg['high']} high-urgency** report(s) needing attention:\n\n"
                    f"{bullets}\n\n"
                    "Let me know if you'd like a sentiment breakdown or department summary."
                )
            elif total == 0:
                reply = (
                    "Good news—there are **no urgent or critical issues** logged yet because the feedback board is currently empty.\n\n"
                    "If you've spotted something urgent in your neighborhood, head to **Feedback** to report it right away."
                )
            else:
                reply = (
                    f"None of the **{total}** current report(s) are marked critical or high-urgency right now. "
                    "Everything logged so far is medium or low priority."
                )

        elif intent == "sentiment_summary":
            if total > 0:
                pos_pct = round(sent["positive"] * 100 / total, 1)
                neg_pct = round(sent["negative"] * 100 / total, 1)
                neu_pct = round(sent["neutral"] * 100 / total, 1)
                reply = (
                    f"Looking at the **{total}** report(s) so far, here's how citizens are feeling:\n\n"
                    f"- **Positive:** {sent['positive']} ({pos_pct}%)\n"
                    f"- **Negative:** {sent['negative']} ({neg_pct}%)\n"
                    f"- **Neutral:** {sent['neutral']} ({neu_pct}%)\n\n"
                    "Would you like to see the most urgent items?"
                )
            else:
                reply = "There aren't any feedback reports yet, so I don't have citizen sentiment data to share just yet."

        elif intent == "department_routing":
            sample_block = "\n\n**Recent matching reports:**\n" + "\n".join(samples[:3]) if samples else ""
            reply = (
                "When you submit feedback, Fixora automatically routes it to the right team:\n\n"
                "- **Public Works:** roads, potholes, streetlights, water & drainage\n"
                "- **Public Safety:** hazards, emergency safety, fire & police concerns\n"
                "- **Transportation:** buses, traffic signals, parking, bike lanes\n"
                "- **Environment:** garbage, waste pickup, recycling, pollution\n"
                "- **Parks and Recreation:** parks, playgrounds, benches, trees"
                f"{sample_block}"
            )

        elif intent == "submit_feedback_help":
            reply = (
                "Submitting a report only takes a minute:\n\n"
                "1. Click **Feedback** in the left menu, then hit **Submit Feedback**.\n"
                "2. Add a short **title**, describe what happened, and include the **location** (and a photo if you have one).\n"
                "3. Hit submit—I'll automatically analyze the urgency and route it to the right department for you."
            )

        elif intent == "farewell":
            reply = "Anytime! If you notice an issue around town or want to check updates later, I'll be right here. Take care!"

        elif intent == "database_summary":
            if total == 0:
                reply = (
                    "The feedback board is currently empty (**0 reports** so far).\n\n"
                    "Once citizens start submitting reports, I can summarize trends, highlight urgent issues, and break down sentiment for you."
                )
            else:
                sample_block = "\n".join(samples[:4]) if samples else "No sample details available."
                reply = (
                    f"Here's a quick snapshot of Fixora (**{total}** total report(s)):\n"
                    f"- **Sentiment:** {sent['positive']} positive, {sent['negative']} negative, {sent['neutral']} neutral\n"
                    f"- **Urgency:** {urg['critical']} critical, {urg['high']} high, {urg['medium']} medium, {urg['low']} low\n\n"
                    f"**Recent highlights:**\n{sample_block}"
                )
        else:
            if samples:
                reply = (
                    f"I want to make sure I answer what you meant by *\"{user_msg}\"*.\n\n"
                    "Here are a couple of related reports I found:\n"
                    + "\n".join(samples[:2])
                    + "\n\nOr if you're looking for help on how to report an issue, use the map, or check urgent trends, just let me know!"
                )
            else:
                reply = (
                    f"I heard you say *\"{user_msg}\"*—could you tell me a little more about what you're looking for?\n\n"
                    "I can help you **report a civic issue**, explain the **map & voting**, or summarize **urgent reports & trends**."
                )

        return ChatAIResult(
            content=reply,
            token_usage=max(12, len(reply.split()) + len(user_msg.split())),
            model=f"{pred.backend} ({pred.tag}:{pred.confidence:.2f})",
        )

    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        return self._fallback.generate_analytics(summary_data)
