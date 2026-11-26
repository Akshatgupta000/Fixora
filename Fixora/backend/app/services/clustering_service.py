import math
import re
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import ClusterMember, Feedback, ProblemCluster, User
from app.services.audit_service import record_audit_event

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "was",
    "were", "are", "been", "not", "but", "near", "our", "your", "there", "here",
    "issue", "problem", "report", "please", "very", "more", "some", "about",
}


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]{3,}", text.lower())
    return [w for w in words if w not in STOPWORDS]


def text_cosine_similarity(text_a: str, text_b: str) -> float:
    tokens_a = _tokenize(text_a)
    tokens_b = _tokenize(text_b)
    if not tokens_a or not tokens_b:
        return 0.0
    vec_a = Counter(tokens_a)
    vec_b = Counter(tokens_b)
    common = set(vec_a.keys()) & set(vec_b.keys())
    dot = sum(vec_a[w] * vec_b[w] for w in common)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return round(min(1.0, dot / (norm_a * norm_b)), 4)


def calculate_deduplicated_population(populations: list[int]) -> tuple[int, int]:
    """Max(P) + 0.7 * Sum(Others) to avoid double-counting overlapping households."""
    if not populations:
        return 0, 0
    cleaned = [max(0, p or 0) for p in populations]
    raw_total = sum(cleaned)
    sorted_pops = sorted(cleaned, reverse=True)
    deduped = round(sorted_pops[0] + sum(sorted_pops[1:]) * 0.7)
    return raw_total, deduped


def _refresh_cluster_population(db: Session, cluster: ProblemCluster) -> None:
    members = db.query(ClusterMember).filter(ClusterMember.cluster_id == cluster.id).all()
    fb_ids = [m.feedback_id for m in members]
    if not fb_ids:
        cluster.raw_total_population = 0
        cluster.deduplicated_population = 0
        return
    feedbacks = db.query(Feedback).filter(Feedback.id.in_(fb_ids)).all()
    pops = [fb.estimated_affected_population or 0 for fb in feedbacks]
    raw_total, deduped = calculate_deduplicated_population(pops)
    cluster.raw_total_population = raw_total
    cluster.deduplicated_population = deduped


def auto_cluster_feedback(db: Session, actor: User, similarity_threshold: float = 0.25) -> list[ProblemCluster]:
    """Group unclustered public/submitted feedback items with matching domain/district and text similarity."""
    clustered_ids = {row[0] for row in db.query(ClusterMember.feedback_id).all()}
    candidates = (
        db.query(Feedback)
        .filter(~Feedback.id.in_(clustered_ids) if clustered_ids else True)
        .order_by(Feedback.created_at.desc())
        .limit(100)
        .all()
    )
    if len(candidates) < 2:
        return []

    visited: set[int] = set()
    created_clusters: list[ProblemCluster] = []

    for i, seed in enumerate(candidates):
        if seed.id in visited:
            continue
        seed_domain = (seed.domain or seed.department_assigned or "General Services").strip()
        seed_district = (seed.district or seed.location or "General").strip()
        seed_text = f"{seed.title} {seed.body}"

        group: list[tuple[Feedback, float]] = [(seed, 1.0)]
        for cand in candidates[i + 1 :]:
            if cand.id in visited:
                continue
            cand_domain = (cand.domain or cand.department_assigned or "General Services").strip()
            if cand_domain.lower() != seed_domain.lower():
                continue
            sim = text_cosine_similarity(seed_text, f"{cand.title} {cand.body}")
            if sim >= similarity_threshold:
                group.append((cand, sim))

        if len(group) >= 2:
            for fb, _ in group:
                visited.add(fb.id)
            pops = [fb.estimated_affected_population or 0 for fb, _ in group]
            raw_total, deduped = calculate_deduplicated_population(pops)
            cluster = ProblemCluster(
                name=f"{seed_domain}: {seed.title[:60]}",
                summary=f"Auto-clustered {len(group)} related civic reports in {seed_district}.",
                domain=seed_domain,
                district=seed_district,
                department_assigned=seed.department_assigned or seed_domain,
                priority=seed.urgency_level or "medium",
                status="proposed",
                raw_total_population=raw_total,
                deduplicated_population=deduped,
                created_by_id=actor.id,
            )
            db.add(cluster)
            db.flush()
            for fb, sim in group:
                db.add(ClusterMember(cluster_id=cluster.id, feedback_id=fb.id, similarity_score=sim))
                fb.topic_cluster = cluster.name
            created_clusters.append(cluster)

    if created_clusters:
        record_audit_event(
            db,
            actor_id=actor.id,
            actor_role=actor.role,
            action="AUTO_CLUSTER_RUN",
            resource_type="ProblemCluster",
            resource_id="batch",
            after_state={"clusters_created": len(created_clusters)},
        )
        db.commit()
        for c in created_clusters:
            db.refresh(c)
    return created_clusters


def split_cluster(
    db: Session,
    *,
    cluster: ProblemCluster,
    feedback_ids_to_extract: list[int],
    new_name: str,
    actor: User,
) -> dict[str, Any]:
    """Split selected feedback items out of an existing cluster into a new cluster."""
    members_to_move = (
        db.query(ClusterMember)
        .filter(ClusterMember.cluster_id == cluster.id, ClusterMember.feedback_id.in_(feedback_ids_to_extract))
        .all()
    )
    if not members_to_move:
        return {"error": "No matching members found in cluster"}

    new_cluster = ProblemCluster(
        name=new_name,
        summary=f"Split from cluster #{cluster.id} ({cluster.name})",
        domain=cluster.domain,
        district=cluster.district,
        department_assigned=cluster.department_assigned,
        priority=cluster.priority,
        status="proposed",
        created_by_id=actor.id,
    )
    db.add(new_cluster)
    db.flush()

    for m in members_to_move:
        m.cluster_id = new_cluster.id

    db.flush()
    _refresh_cluster_population(db, cluster)
    _refresh_cluster_population(db, new_cluster)

    record_audit_event(
        db,
        actor_id=actor.id,
        actor_role=actor.role,
        action="CLUSTER_SPLIT",
        resource_type="ProblemCluster",
        resource_id=cluster.id,
        after_state={"new_cluster_id": new_cluster.id, "moved_feedback_ids": feedback_ids_to_extract},
    )
    db.commit()
    db.refresh(cluster)
    db.refresh(new_cluster)
    return {"original_cluster": cluster, "new_cluster": new_cluster}

