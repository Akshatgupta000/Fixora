"""Seed Fixora's PostgreSQL database with the 2,000-row civic complaints dataset."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.models import AIAnalysis, Feedback, FeedbackComment, User

DATA_PATH = Path(__file__).resolve().parent / "data" / "complaints_with_replies.json"
SEED_USER_EMAIL = "civic-dataset@fixora.local"


def _get_or_create_seed_user(db: Any) -> User:
    user = db.execute(select(User).where(User.email == SEED_USER_EMAIL)).scalar_one_or_none()
    if user is not None:
        return user
    user = User(
        name="Bengaluru Civic Reports",
        email=SEED_USER_EMAIL,
        role="citizen",
        is_active=True,
        password=hash_password(uuid.uuid4().hex),
        location="Bengaluru",
    )
    db.add(user)
    db.flush()
    return user


def seed_complaints(data_path: Path = DATA_PATH) -> dict[str, int]:
    with open(data_path, "r", encoding="utf-8") as f:
        records: list[dict[str, Any]] = json.load(f)

    db = SessionLocal()
    try:
        seed_user = _get_or_create_seed_user(db)
        existing_codes = set(
            db.execute(
                select(Feedback.tracking_code).where(Feedback.tracking_code.is_not(None))
            ).scalars().all()
        )

        inserted = 0
        skipped = 0
        batch_size = 200
        pending_items: list[tuple[Feedback, dict[str, Any]]] = []

        for rec in records:
            code = rec["id"]
            if code in existing_codes:
                skipped += 1
                continue

            prio = str(rec["priority"]).strip().lower()
            if prio not in {"critical", "high", "medium", "low"}:
                prio = "medium"

            status = "in_progress" if str(rec["status"]).strip().lower() == "in progress" else "under_review"

            fb = Feedback(
                user_id=seed_user.id,
                title=str(rec["query"])[:255],
                body=(
                    f"{rec['query']}. Category: {rec['category']} ({rec['issue_type']}). "
                    f"Target resolution: {rec['target_resolution']}."
                ),
                location=rec["location"],
                district="Bengaluru",
                tracking_code=code,
                service=rec["category"],
                is_public=True,
                sentiment="negative",
                status=status,
                feedback_type="complaint",
                urgency_level=prio,
                severity=prio,
                intent=rec["category"],
                topic_cluster=rec["issue_type"],
                department_assigned=rec["department"],
                domain=rec["issue_type"],
                subdomain=rec["category"],
                latitude=rec.get("latitude"),
                longitude=rec.get("longitude"),
                address=f"{rec['location']}, Bengaluru",
                public_safety_concern=(prio == "critical"),
            )
            db.add(fb)
            pending_items.append((fb, rec))
            existing_codes.add(code)
            inserted += 1

            if len(pending_items) >= batch_size:
                db.flush()
                for item_fb, item_rec in pending_items:
                    db.add(
                        AIAnalysis(
                            feedback_id=item_fb.id,
                            sentiment="negative",
                            suggested_tags=[item_rec["issue_type"], item_rec["category"].lower()],
                            summary=item_rec["query"],
                            department_suggestion=item_rec["department"],
                            severity=item_fb.severity,
                            urgency=item_fb.urgency_level,
                            confidence=0.95,
                            is_spam=False,
                            is_toxic=False,
                            is_fallback=False,
                        )
                    )
                    if item_rec.get("reply"):
                        db.add(
                            FeedbackComment(
                                feedback_id=item_fb.id,
                                user_id=seed_user.id,
                                content=item_rec["reply"],
                                is_pinned=True,
                            )
                        )
                db.commit()
                pending_items.clear()

        if pending_items:
            db.flush()
            for item_fb, item_rec in pending_items:
                db.add(
                    AIAnalysis(
                        feedback_id=item_fb.id,
                        sentiment="negative",
                        suggested_tags=[item_rec["issue_type"], item_rec["category"].lower()],
                        summary=item_rec["query"],
                        department_suggestion=item_rec["department"],
                        severity=item_fb.severity,
                        urgency=item_fb.urgency_level,
                        confidence=0.95,
                        is_spam=False,
                        is_toxic=False,
                        is_fallback=False,
                    )
                )
                if item_rec.get("reply"):
                    db.add(
                        FeedbackComment(
                            feedback_id=item_fb.id,
                            user_id=seed_user.id,
                            content=item_rec["reply"],
                            is_pinned=True,
                        )
                    )
            db.commit()

        total_in_db = db.query(Feedback).count()
        return {"inserted": inserted, "skipped": skipped, "total_feedback": total_in_db}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    stats = seed_complaints()
    print("Database seed complete:", stats)
