from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import Feedback, FeedbackComment, User
from app.schemas.feedback import FeedbackCommentCreate, FeedbackCommentOut, FeedbackCommentUpdate

router = APIRouter(tags=["Comments"])


@router.get("/feedback/{feedback_id}/comments")
def list_comments(feedback_id: int, db: Session = Depends(get_db)) -> dict[str, list[FeedbackCommentOut]]:
    comments = (
        db.query(FeedbackComment)
        .options(
            joinedload(FeedbackComment.user),
            joinedload(FeedbackComment.replies).joinedload(FeedbackComment.user),
        )
        .filter(FeedbackComment.feedback_id == feedback_id, FeedbackComment.parent_id.is_(None))
        .order_by(desc(FeedbackComment.is_pinned), desc(FeedbackComment.created_at))
        .all()
    )
    return {"comments": [FeedbackCommentOut.model_validate(c) for c in comments]}


@router.post("/feedback/{feedback_id}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(
    feedback_id: int,
    payload: FeedbackCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")

    if payload.parent_id is not None:
        parent = db.query(FeedbackComment).filter(FeedbackComment.id == payload.parent_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent comment not found")

    comment = FeedbackComment(
        feedback_id=fb.id,
        user_id=current_user.id,
        parent_id=payload.parent_id,
        content=payload.content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return {"message": "Comment added successfully", "comment": FeedbackCommentOut.model_validate(comment)}


@router.put("/feedback/comments/{comment_id}")
def update_comment(
    comment_id: int,
    payload: FeedbackCommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    comment = db.query(FeedbackComment).filter(FeedbackComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if current_user.id != comment.user_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="You do not own this comment.")

    comment.content = payload.content
    db.commit()
    db.refresh(comment)
    return {"message": "Comment updated successfully", "comment": FeedbackCommentOut.model_validate(comment)}


@router.delete("/feedback/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    comment = db.query(FeedbackComment).filter(FeedbackComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if current_user.id != comment.user_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="You do not own this comment.")

    db.delete(comment)
    db.commit()
    return {"message": "Comment deleted successfully"}


@router.post("/feedback/comments/{comment_id}/toggle-pin")
def toggle_pin_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    comment = db.query(FeedbackComment).filter(FeedbackComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if current_user.id != comment.user_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="You are not authorized to pin this comment")

    comment.is_pinned = not comment.is_pinned
    db.commit()
    return {
        "message": "Comment pinned successfully" if comment.is_pinned else "Comment unpinned successfully",
        "is_pinned": comment.is_pinned,
    }

