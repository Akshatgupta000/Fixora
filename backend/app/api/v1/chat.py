from datetime import datetime, timezone
import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.logging import logger
from app.database.session import get_db
from app.models.models import Conversation, User
from app.schemas.chat import ConversationOut, MessageOut, SendMessageRequest, SendMessageResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["AI Chat"])


@router.get("/conversations")
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, list[ConversationOut]]:
    items = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id, Conversation.is_active.is_(True))
        .order_by(desc(Conversation.last_activity_at))
        .limit(20)
        .all()
    )
    return {"conversations": [ConversationOut.model_validate(c) for c in items]}


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, ConversationOut]:
    now = datetime.now(timezone.utc)
    conv = Conversation(
        user_id=current_user.id,
        title=f"New Conversation {now.strftime('%b %d, %Y %I:%M %p')}",
        is_active=True,
        last_activity_at=now,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"conversation": ConversationOut.model_validate(conv)}


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, ConversationOut]:
    conv = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    return {"conversation": ConversationOut.model_validate(conv)}


@router.post("/conversations/{conversation_id}/messages", response_model=SendMessageResponse)
def send_message(
    conversation_id: int,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SendMessageResponse:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    service = ChatService()
    try:
        result = service.process_message(db, conv, payload.message, current_user=current_user)
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to process chat message for conversation_id=%s: %s", conversation_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process your message right now. Please try again.",
        )
    return SendMessageResponse(
        success=True,
        user_message=MessageOut.model_validate(result["user_message"]),
        assistant_message=MessageOut.model_validate(result["assistant_message"]),
        token_usage=result["token_usage"],
    )


@router.post("/conversations/{conversation_id}/messages/stream")
def stream_message(
    conversation_id: int,
    payload: SendMessageRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    service = ChatService()

    async def event_generator():
        stream = service.stream_message(db, conv, payload.message, current_user=current_user)
        try:
            for event in stream:
                if await request.is_disconnected():
                    break
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:
            db.rollback()
            logger.exception("Streaming error for conversation_id=%s: %s", conversation_id, exc)
            yield f"data: {json.dumps({'type': 'error', 'detail': 'Unable to process your message right now. Please try again.'})}\n\n"
        finally:
            stream.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    conv.is_active = False
    db.commit()
    return {"success": True}

