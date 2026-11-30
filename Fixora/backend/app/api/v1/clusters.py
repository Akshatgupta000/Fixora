from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.models import ClusterMember, Feedback, ProblemCluster, User
from app.schemas.civic import ClusterCreate, ClusterOut, ClusterSplitRequest, ClusterUpdate
from app.services.ai_service import invalidate_analytics_cache
from app.services.audit_service import record_audit_event
from app.services.clustering_service import (
    _refresh_cluster_population,
    auto_cluster_feedback,
    split_cluster,
)

router = APIRouter(prefix="/clusters", tags=["Issue Clusters"])


@router.get("", response_model=list[ClusterOut])
def list_clusters(
    domain: str | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
) -> list[ClusterOut]:
    q = db.query(ProblemCluster).options(joinedload(ProblemCluster.members))
    if domain:
        q = q.filter(ProblemCluster.domain == domain)
    if status_filter:
        q = q.filter(ProblemCluster.status == status_filter)
    clusters = q.order_by(desc(ProblemCluster.created_at)).all()
    return [ClusterOut.model_validate(c) for c in clusters]


@router.post("/auto-cluster", response_model=list[ClusterOut])
def trigger_auto_cluster(
    similarity_threshold: float = 0.25,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> list[ClusterOut]:
    created = auto_cluster_feedback(db, actor=officer, similarity_threshold=similarity_threshold)
    return [ClusterOut.model_validate(c) for c in created]


@router.post("", response_model=ClusterOut, status_code=status.HTTP_201_CREATED)
def create_cluster(
    payload: ClusterCreate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ClusterOut:
    cluster = ProblemCluster(
        name=payload.name,
        summary=payload.summary,
        domain=payload.domain,
        district=payload.district,
        department_assigned=payload.department_assigned or payload.domain,
        priority=payload.priority,
        status="proposed",
        created_by_id=officer.id,
    )
    db.add(cluster)
    db.flush()

    for fb_id in payload.feedback_ids:
        fb = db.query(Feedback).filter(Feedback.id == fb_id).first()
        if fb:
            db.add(ClusterMember(cluster_id=cluster.id, feedback_id=fb.id, similarity_score=1.0))
            fb.topic_cluster = cluster.name

    db.flush()
    _refresh_cluster_population(db, cluster)
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="CLUSTER_CREATED",
        resource_type="ProblemCluster",
        resource_id=cluster.id,
        after_state={"name": cluster.name, "feedback_ids": payload.feedback_ids},
    )
    db.commit()
    db.refresh(cluster)
    invalidate_analytics_cache()
    return ClusterOut.model_validate(cluster)


@router.get("/{cluster_id}", response_model=ClusterOut)
def get_cluster(cluster_id: int, db: Session = Depends(get_db)) -> ClusterOut:
    cluster = (
        db.query(ProblemCluster)
        .options(joinedload(ProblemCluster.members))
        .filter(ProblemCluster.id == cluster_id)
        .first()
    )
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    return ClusterOut.model_validate(cluster)


@router.patch("/{cluster_id}", response_model=ClusterOut)
def update_cluster(
    cluster_id: int,
    payload: ClusterUpdate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ClusterOut:
    cluster = (
        db.query(ProblemCluster)
        .options(joinedload(ProblemCluster.members))
        .filter(ProblemCluster.id == cluster_id)
        .first()
    )
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")

    prev_status = cluster.status
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(cluster, k, v)
    cluster.reviewed_by_id = officer.id

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="CLUSTER_UPDATED",
        resource_type="ProblemCluster",
        resource_id=cluster.id,
        before_state={"status": prev_status},
        after_state={"status": cluster.status},
        reason=payload.review_notes,
    )
    db.commit()
    db.refresh(cluster)
    invalidate_analytics_cache()
    return ClusterOut.model_validate(cluster)


@router.post("/{cluster_id}/split")
def split_existing_cluster(
    cluster_id: int,
    payload: ClusterSplitRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    cluster = db.query(ProblemCluster).filter(ProblemCluster.id == cluster_id).first()
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")

    result = split_cluster(
        db,
        cluster=cluster,
        feedback_ids_to_extract=payload.feedback_ids,
        new_name=payload.new_name,
        actor=officer,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return {
        "original_cluster": ClusterOut.model_validate(result["original_cluster"]),
        "new_cluster": ClusterOut.model_validate(result["new_cluster"]),
    }

