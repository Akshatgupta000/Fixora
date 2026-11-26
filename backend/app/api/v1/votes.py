from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.models import Feedback, FeedbackVote, User
from app.schemas.feedback import FeedbackVoteCreate, VoteCountsOut

router = APIRouter(tags=["Votes"])


@router.post("/feedback/vote")
def vote_feedback(
    payload: FeedbackVoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    fb = db.query(Feedback).filter(Feedback.id == payload.feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")

    existing = (
        db.query(FeedbackVote)
        .filter(FeedbackVote.feedback_id == fb.id, FeedbackVote.user_id == current_user.id)
        .first()
    )

    if existing:
        if existing.vote == payload.vote:
            db.delete(existing)
            db.commit()
            return {"message": "Vote removed successfully", "voteStatus": None}
        existing.vote = payload.vote
        db.commit()
        return {"message": "Vote updated successfully", "voteStatus": payload.vote}

    new_vote = FeedbackVote(feedback_id=fb.id, user_id=current_user.id, vote=payload.vote)
    db.add(new_vote)
    db.commit()
    return {"message": "Vote recorded successfully", "voteStatus": payload.vote}


@router.get("/feedback/{feedback_id}/votes", response_model=VoteCountsOut)
def get_vote_counts(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> VoteCountsOut:
    upvotes = (
        db.query(func.count(FeedbackVote.id))
        .filter(FeedbackVote.feedback_id == feedback_id, FeedbackVote.vote == "upvote")
        .scalar()
        or 0
    )
    downvotes = (
        db.query(func.count(FeedbackVote.id))
        .filter(FeedbackVote.feedback_id == feedback_id, FeedbackVote.vote == "downvote")
        .scalar()
        or 0
    )
    user_vote = None
    if current_user:
        v = (
            db.query(FeedbackVote)
            .filter(FeedbackVote.feedback_id == feedback_id, FeedbackVote.user_id == current_user.id)
            .first()
        )
        user_vote = v.vote if v else None

    return VoteCountsOut(
        upvotes=upvotes,
        downvotes=downvotes,
        total=upvotes - downvotes,
        userVote=user_vote,
    )

