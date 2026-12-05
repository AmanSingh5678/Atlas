from fastapi import APIRouter

from app.api.v1.endpoints import (
    agent,
    analytics,
    auth,
    chat,
    code,
    documents,
    eval as eval_endpoints,
    github,
    organizations,
    projects,
    search,
    users,
    workspaces,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(github.router, prefix="/github", tags=["github"])
api_router.include_router(code.router, prefix="/code", tags=["code"])
api_router.include_router(agent.router, prefix="/agent", tags=["agent"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(eval_endpoints.router, prefix="/eval", tags=["eval"])
