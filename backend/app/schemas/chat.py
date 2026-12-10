from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    conversation_id: int
    role: str
    content: str
    metadata: Optional[Any] = Field(None, validation_alias="meta_data")
    token_count: int = 0
    created_at: Optional[datetime] = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: Optional[str] = None
    user_id: int
    token_usage: int = 0
    last_activity_at: Optional[datetime] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    messages: list[MessageOut] = Field(default_factory=list)


class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class SendMessageResponse(BaseModel):
    success: bool = True
    user_message: MessageOut
    assistant_message: MessageOut
    token_usage: int

