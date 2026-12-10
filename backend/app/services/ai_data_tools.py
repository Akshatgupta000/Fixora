"""Strictly read-only, allowlisted database query tools for Fixora AI Assistant."""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.api.deps import OFFICER_ROLES
from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.community import Group
from app.models.models import Feedback, Project, User


class AIDataTools:
    """Allowlisted, RBAC-scoped read-only queries for the AI Assistant."""

    @staticmethod
    def get_aishe_summary(db: Session) -> dict[str, Any]:
        total_universities = db.query(func.count(AISHEUniversity.id)).scalar() or 0
        total_colleges = db.query(func.count(AISHECollege.id)).scalar() or 0
        states = (
            db.query(func.count(func.distinct(AISHEUniversity.state)))
            .filter(AISHEUniversity.state.is_not(None))
            .scalar()
            or 0
        )
        return {
            "total_universities": total_universities,
            "total_colleges": total_colleges,
            "states_covered": states,
        }

    @staticmethod
    def get_top_states(db: Session, entity: str = "universities", limit: int = 5) -> list[tuple[str, int]]:
        limit = max(1, min(limit, 10))
        model = AISHECollege if entity == "colleges" else AISHEUniversity
        rows = (
            db.query(model.state, func.count(model.id).label("cnt"))
            .filter(model.state.is_not(None))
            .group_by(model.state)
            .order_by(desc("cnt"))
            .limit(limit)
            .all()
        )
        return [(str(r[0]), int(r[1])) for r in rows]

    @staticmethod
    def get_state_count(db: Session, state: str, entity: str = "universities") -> dict[str, Any]:
        clean = state.strip()
        if not clean:
            return {"state": "", "count": 0, "entity": entity}
        model = AISHECollege if entity == "colleges" else AISHEUniversity
        cnt = (
            db.query(func.count(model.id))
            .filter(model.state.ilike(f"%{clean}%"))
            .scalar()
            or 0
        )
        return {"state": clean, "count": int(cnt), "entity": entity}

    @staticmethod
    def search_universities(db: Session, query: str, limit: int = 5) -> list[dict[str, Any]]:
        clean = query.strip()
        if not clean:
            return []
        rows = (
            db.query(AISHEUniversity)
            .filter(AISHEUniversity.name.ilike(f"%{clean}%"))
            .order_by(AISHEUniversity.name.asc())
            .limit(max(1, min(limit, 10)))
            .all()
        )
        return [
            {"aishe_code": r.aishe_code, "name": r.name, "state": r.state, "type": r.university_type}
            for r in rows
        ]

    @staticmethod
    def list_universities_by_state(db: Session, state: str, limit: int = 5) -> list[dict[str, Any]]:
        clean = state.strip()
        if not clean:
            return []
        rows = (
            db.query(AISHEUniversity.aishe_code, AISHEUniversity.name, AISHEUniversity.state, AISHEUniversity.university_type)
            .filter(AISHEUniversity.state.ilike(f"%{clean}%"))
            .order_by(AISHEUniversity.name.asc())
            .limit(max(1, min(limit, 10)))
            .all()
        )
        return [
            {"aishe_code": r[0], "name": r[1], "state": r[2], "type": r[3]}
            for r in rows
        ]

    @staticmethod
    def list_universities_by_state(db: Session, state: str, limit: int = 5) -> list[dict[str, Any]]:
        clean = state.strip()
        if not clean:
            return []
        rows = (
            db.query(AISHEUniversity)
            .filter(AISHEUniversity.state.ilike(f"%{clean}%"))
            .order_by(AISHEUniversity.name.asc())
            .limit(max(1, min(limit, 10)))
            .all()
        )
        return [
            {"aishe_code": r.aishe_code, "name": r.name, "state": r.state, "type": r.university_type}
            for r in rows
        ]

    @staticmethod
    def list_universities_by_state(db: Session, state: str, limit: int = 5) -> list[dict[str, Any]]:
        clean = state.strip()
        if not clean:
            return []
        rows = (
            db.query(AISHEUniversity.aishe_code, AISHEUniversity.name, AISHEUniversity.state, AISHEUniversity.university_type)
            .filter(AISHEUniversity.state.ilike(f"%{clean}%"))
            .order_by(AISHEUniversity.name.asc())
            .limit(max(1, min(limit, 10)))
            .all()
        )
        return [
            {"aishe_code": r[0], "name": r[1], "state": r[2], "type": r[3]}
            for r in rows
        ]

    @staticmethod
    def search_colleges(db: Session, query: str, limit: int = 5) -> list[dict[str, Any]]:
        clean = query.strip()
        if not clean:
            return []
        rows = (
            db.query(AISHECollege)
            .filter(AISHECollege.name.ilike(f"%{clean}%"))
            .order_by(AISHECollege.name.asc())
            .limit(max(1, min(limit, 10)))
            .all()
        )
        return [
            {"aishe_code": r.aishe_code, "name": r.name, "state": r.state, "type": r.college_type}
            for r in rows
        ]

    @staticmethod
    def get_feedback_stats(db: Session, current_user: Optional[User]) -> dict[str, Any]:
        q = db.query(Feedback)
        if current_user is None:
            q = q.filter(Feedback.is_public.is_(True))
        elif current_user.role not in OFFICER_ROLES:
            q = q.filter(or_(Feedback.is_public.is_(True), Feedback.user_id == current_user.id))

        total = q.with_entities(func.count(Feedback.id)).scalar() or 0
        by_status = {
            str(s or "unknown"): int(c)
            for s, c in q.with_entities(Feedback.status, func.count(Feedback.id)).group_by(Feedback.status).all()
        }
        by_urgency = {
            str(u or "unknown"): int(c)
            for u, c in q.with_entities(Feedback.urgency_level, func.count(Feedback.id))
            .group_by(Feedback.urgency_level)
            .all()
        }
        return {"total": int(total), "by_status": by_status, "by_urgency": by_urgency}

    @staticmethod
    def list_feedback(
        db: Session,
        current_user: Optional[User],
        urgency: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        q = db.query(Feedback)
        if current_user is None:
            q = q.filter(Feedback.is_public.is_(True))
        elif current_user.role not in OFFICER_ROLES:
            q = q.filter(or_(Feedback.is_public.is_(True), Feedback.user_id == current_user.id))
        if urgency:
            q = q.filter(Feedback.urgency_level == urgency)
        rows = q.order_by(desc(Feedback.created_at)).limit(max(1, min(limit, 10))).all()
        return [
            {
                "id": r.id,
                "title": r.title,
                "location": r.location or "N/A",
                "urgency": r.urgency_level or "unknown",
                "sentiment": r.sentiment or "neutral",
                "status": r.status or "open",
            }
            for r in rows
        ]

    @staticmethod
    def get_groups_summary(db: Session, current_user: Optional[User]) -> dict[str, Any]:
        q = db.query(Group)
        if current_user is None:
            q = q.filter(Group.visibility == "public")
        elif current_user.role not in OFFICER_ROLES:
            q = q.filter(or_(Group.visibility == "public", Group.creator_id == current_user.id))
        total = q.with_entities(func.count(Group.id)).scalar() or 0
        return {"total_accessible_groups": int(total)}

    @staticmethod
    def get_projects_summary(db: Session) -> dict[str, Any]:
        total = db.query(func.count(Project.id)).scalar() or 0
        by_status = {
            str(s or "unknown"): int(c)
            for s, c in db.query(Project.status, func.count(Project.id)).group_by(Project.status).all()
        }
        return {"total_projects": int(total), "by_status": by_status}

