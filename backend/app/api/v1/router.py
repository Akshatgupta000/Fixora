from fastapi import APIRouter

from app.api.v1 import (
    aishe,
    analytics,
    auth,
    challenges,
    chat,
    clusters,
    comments,
    community_profile,
    community_projects,
    feedback,
    groups,
    institutions,
    map,
    matching,
    notifications,
    organizations,
    projects,
    votes,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(institutions.router)
api_router.include_router(feedback.router)
api_router.include_router(comments.router)
api_router.include_router(votes.router)
api_router.include_router(analytics.router)
api_router.include_router(map.router)
api_router.include_router(chat.router)
api_router.include_router(clusters.router)
api_router.include_router(groups.router)
api_router.include_router(community_profile.router)
api_router.include_router(organizations.router)
api_router.include_router(challenges.router)
api_router.include_router(matching.router)
api_router.include_router(community_projects.router)
api_router.include_router(projects.router)
api_router.include_router(notifications.router)
api_router.include_router(aishe.router)
