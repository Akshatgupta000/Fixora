from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.models import Feedback, PriorityAssessment, PriorityDecision, User
from app.services.audit_service import create_notification, record_audit_event

PRIORITY_WEIGHTS = {
    "SEVERITY": 0.30,
    "POPULATION": 0.25,
    "URGENCY": 0.20,
    "PUBLIC_SAFETY": 0.15,
    "RECURRENCE": 0.10,
}

ALGORITHM_VERSION = "priority-v1.0.0"


def _normalize_level(val: Optional[str]) -> float:
    mapping = {"critical": 100.0, "high": 75.0, "medium": 50.0, "low": 25.0}
    return mapping.get((val or "medium").lower(), 50.0)


def _normalize_population(population: Optional[int]) -> float:
    if not population or population <= 0:
        return 10.0
    if population <= 25:
        return 20.0
    if population <= 100:
        return 40.0
    if population <= 500:
        return 65.0
    if population <= 1500:
        return 80.0
    if population <= 5000:
        return 90.0
    return 100.0


def _normalize_public_safety(concern: Optional[bool]) -> float:
    return 100.0 if concern else 20.0


def _normalize_recurrence(recurrence: Optional[str]) -> float:
    mapping = {
        "continuous": 100.0,
        "recurring_daily": 85.0,
        "recurring_weekly": 70.0,
        "recurring_seasonal": 50.0,
        "once": 20.0,
    }
    return mapping.get((recurrence or "once").lower(), 20.0)


def calculate_priority(
    *,
    severity: Optional[str] = None,
    urgency: Optional[str] = None,
    population: Optional[int] = None,
    public_safety_concern: Optional[bool] = None,
    recurrence: Optional[str] = None,
) -> dict[str, Any]:
    sev_score = _normalize_level(severity)
    pop_score = _normalize_population(population)
    urg_score = _normalize_level(urgency)
    safety_score = _normalize_public_safety(public_safety_concern)
    rec_score = _normalize_recurrence(recurrence)

    sev_contr = round(sev_score * PRIORITY_WEIGHTS["SEVERITY"], 2)
    pop_contr = round(pop_score * PRIORITY_WEIGHTS["POPULATION"], 2)
    urg_contr = round(urg_score * PRIORITY_WEIGHTS["URGENCY"], 2)
    safety_contr = round(safety_score * PRIORITY_WEIGHTS["PUBLIC_SAFETY"], 2)
    rec_contr = round(rec_score * PRIORITY_WEIGHTS["RECURRENCE"], 2)

    total_score = round(sev_contr + pop_contr + urg_contr + safety_contr + rec_contr, 2)

    if total_score >= 80:
        recommended = "critical"
    elif total_score >= 60:
        recommended = "high"
    elif total_score >= 40:
        recommended = "medium"
    else:
        recommended = "low"

    factor_breakdown = [
        {
            "factor": "severity",
            "name": "Problem Severity",
            "rawValue": (severity or "medium").upper(),
            "normalizedScore": sev_score,
            "weight": PRIORITY_WEIGHTS["SEVERITY"],
            "contribution": sev_contr,
            "explanation": f"Severity assessed as {(severity or 'medium').upper()}, scaled to {sev_score}/100.",
        },
        {
            "factor": "population",
            "name": "Estimated Affected Population",
            "rawValue": population or 0,
            "normalizedScore": pop_score,
            "weight": PRIORITY_WEIGHTS["POPULATION"],
            "contribution": pop_contr,
            "explanation": f"Estimated affected population of {population or 0} normalized to {pop_score}/100.",
        },
        {
            "factor": "urgency",
            "name": "Response Urgency",
            "rawValue": (urgency or "medium").upper(),
            "normalizedScore": urg_score,
            "weight": PRIORITY_WEIGHTS["URGENCY"],
            "contribution": urg_contr,
            "explanation": f"Urgency assessed as {(urgency or 'medium').upper()}, scaled to {urg_score}/100.",
        },
        {
            "factor": "publicSafety",
            "name": "Public Safety Hazard",
            "rawValue": bool(public_safety_concern),
            "normalizedScore": safety_score,
            "weight": PRIORITY_WEIGHTS["PUBLIC_SAFETY"],
            "contribution": safety_contr,
            "explanation": (
                "Active public safety concern identified (100/100)."
                if public_safety_concern
                else "No immediate direct public safety hazard reported (20/100)."
            ),
        },
        {
            "factor": "recurrence",
            "name": "Problem Recurrence",
            "rawValue": (recurrence or "once").upper(),
            "normalizedScore": rec_score,
            "weight": PRIORITY_WEIGHTS["RECURRENCE"],
            "contribution": rec_contr,
            "explanation": f"Recurrence pattern is {(recurrence or 'once').upper()}, scaled to {rec_score}/100.",
        },
    ]

    return {
        "severity_score": sev_score,
        "population_score": pop_score,
        "urgency_score": urg_score,
        "public_safety_score": safety_score,
        "recurrence_score": rec_score,
        "priority_score": total_score,
        "recommended_priority": recommended,
        "factor_breakdown": factor_breakdown,
        "algorithm_version": ALGORITHM_VERSION,
        "calculated_at": datetime.now(timezone.utc).isoformat(),
    }


def upsert_priority_assessment(db: Session, feedback: Feedback) -> PriorityAssessment:
    calc = calculate_priority(
        severity=feedback.severity or feedback.urgency_level,
        urgency=feedback.urgency_level,
        population=feedback.estimated_affected_population,
        public_safety_concern=feedback.public_safety_concern,
        recurrence=feedback.recurrence,
    )
    existing = db.query(PriorityAssessment).filter(PriorityAssessment.feedback_id == feedback.id).first()
    if existing:
        existing.severity_score = calc["severity_score"]
        existing.population_score = calc["population_score"]
        existing.urgency_score = calc["urgency_score"]
        existing.public_safety_score = calc["public_safety_score"]
        existing.recurrence_score = calc["recurrence_score"]
        existing.priority_score = calc["priority_score"]
        existing.recommended_priority = calc["recommended_priority"]
        existing.factor_breakdown = calc["factor_breakdown"]
        existing.algorithm_version = calc["algorithm_version"]
        assessment = existing
    else:
        assessment = PriorityAssessment(
            feedback_id=feedback.id,
            severity_score=calc["severity_score"],
            population_score=calc["population_score"],
            urgency_score=calc["urgency_score"],
            public_safety_score=calc["public_safety_score"],
            recurrence_score=calc["recurrence_score"],
            priority_score=calc["priority_score"],
            recommended_priority=calc["recommended_priority"],
            factor_breakdown=calc["factor_breakdown"],
            algorithm_version=calc["algorithm_version"],
        )
        db.add(assessment)
    db.flush()
    return assessment


def override_priority(
    db: Session,
    *,
    feedback: Feedback,
    officer: User,
    final_priority: str,
    reason: str,
    notes: Optional[str] = None,
) -> PriorityDecision:
    assessment = feedback.priority_assessment or upsert_priority_assessment(db, feedback)
    decision_type = "ACCEPTED" if final_priority == assessment.recommended_priority else "MODIFIED"

    decision = PriorityDecision(
        feedback_id=feedback.id,
        officer_id=officer.id,
        original_score=assessment.priority_score,
        recommended_priority=assessment.recommended_priority,
        final_priority=final_priority,
        decision_type=decision_type,
        reason=reason,
        notes=notes,
    )
    prev_urgency = feedback.urgency_level
    feedback.urgency_level = final_priority
    db.add(decision)

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="PRIORITY_OVERRIDE",
        resource_type="Feedback",
        resource_id=feedback.id,
        before_state={"priority": prev_urgency, "recommended": assessment.recommended_priority, "score": assessment.priority_score},
        after_state={"priority": final_priority, "decision_type": decision_type},
        reason=reason,
    )
    create_notification(
        db,
        user_id=feedback.user_id,
        title="Issue Priority Updated",
        message=f"Priority for '{feedback.title}' was set to {final_priority.upper()} by an officer.",
        notif_type="PRIORITY",
        resource_type="Feedback",
        resource_id=feedback.id,
    )
    db.commit()
    db.refresh(decision)
    return decision

