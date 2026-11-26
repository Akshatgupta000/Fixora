from fastapi import APIRouter

from app.api.v1 import analytics, auth, chat, comments, feedback, map, votes

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(feedback.router)
api_router.include_router(comments.router)
api_router.include_router(votes.router)
api_router.include_router(analytics.router)
api_router.include_router(map.router)
api_router.include_router(chat.router)

