from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_session
from app.dependencies.mini_auth import (
    MiniUser,
    get_mini_user,
    require_enterprise_admin,
    require_verified,
)
from app.models import ScopedResource


Base.metadata.create_all(bind=engine)
app = FastAPI(title="Mini member authorization API")


def mini_tier(tier: str) -> Callable:
    def mark(endpoint: Callable) -> Callable:
        endpoint.__mini_tier__ = tier
        return endpoint

    return mark


def scoped_statement(model: type[ScopedResource], user: MiniUser) -> Select:
    """Apply tenant and site scope from verified claims to every resource lookup."""
    return select(model).where(model.org_id == user.org_id, model.site_id == user.site_id)


@mini_tier("公开")
@app.get("/api/mini/home")
async def home():
    return {"items": []}


@mini_tier("公开")
@app.get("/api/mini/resources")
async def resource_list(limit: Annotated[int, Query(ge=1, le=100)] = 20):
    # Public catalog data is an integration stub; tenant-owned queries use scoped_statement.
    return {"items": [], "limit": limit}


@mini_tier("公开")
@app.get("/api/mini/resources/{resource_id}")
async def resource_detail(resource_id: UUID):
    # Public catalog detail is an integration stub until the catalog service is connected.
    raise HTTPException(status_code=404, detail="NOT_FOUND")


@mini_tier("公开")
@app.get("/api/mini/map")
async def map_items():
    return {"items": []}


@mini_tier("需登录")
@app.get("/api/mini/me")
async def me(user: Annotated[MiniUser, Depends(get_mini_user)]):
    return {
        "id": user.subject,
        "org_id": str(user.org_id),
        "site_id": str(user.site_id),
        "auth_status": user.auth_status,
        "enterprise_role": user.enterprise_role,
    }


@mini_tier("需登录")
@app.get("/api/mini/verification")
async def verification(user: Annotated[MiniUser, Depends(get_mini_user)]):
    return {"auth_status": user.auth_status}


@mini_tier("需认证")
@app.post("/api/mini/resources")
async def publish_resource(user: Annotated[MiniUser, Depends(require_verified)]):
    return {"accepted": True, "org_id": str(user.org_id), "site_id": str(user.site_id)}


@mini_tier("需认证")
@app.post("/api/mini/match-intents")
async def create_match_intent(user: Annotated[MiniUser, Depends(require_verified)]):
    return {"accepted": True, "org_id": str(user.org_id), "site_id": str(user.site_id)}


@mini_tier("需认证")
@app.get("/api/mini/my-resources")
async def my_resources(
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[MiniUser, Depends(require_verified)],
):
    rows = session.scalars(
        scoped_statement(ScopedResource, user).where(ScopedResource.owner_id == user.subject)
    ).all()
    return {"items": [str(row.id) for row in rows]}


_RESOURCE_ACTIONS = {
    "resource_edit": "需认证",
    "resource_unpublish": "需认证",
    "match_intent_revoke": "需认证",
    "enterprise_change_request_revoke": "需企业管理员",
    "resource_publish_revoke": "需认证",
    "match_intent_edit": "需认证",
}


def register_resource_action(kind: str, path: str, method: str = "delete") -> None:
    async def action(
        resource_id: UUID,
        session: Annotated[Session, Depends(get_session)],
        user: Annotated[MiniUser, Depends(get_mini_user)],
    ):
        row = session.scalar(
            scoped_statement(ScopedResource, user).where(
                ScopedResource.id == resource_id,
                ScopedResource.kind == kind,
            )
        )
        if row is None:
            raise HTTPException(status_code=404, detail="NOT_FOUND")
        if _RESOURCE_ACTIONS[kind] == "需企业管理员":
            await require_enterprise_admin(user)
        elif user.auth_status != "verified":
            await require_verified(user)
        session.delete(row)
        session.commit()
        return {"deleted": True}

    action.__name__ = f"{kind}_action"
    action.__mini_tier__ = _RESOURCE_ACTIONS[kind]
    app.add_api_route(path, action, methods=[method.upper()], name=action.__name__)


register_resource_action("resource_edit", "/api/mini/resources/{resource_id}/edit", "patch")
register_resource_action("resource_unpublish", "/api/mini/resources/{resource_id}/unpublish")
register_resource_action("match_intent_revoke", "/api/mini/match-intents/{resource_id}/revoke")
register_resource_action("enterprise_change_request_revoke", "/api/mini/enterprise/change-requests/{resource_id}/revoke")
register_resource_action("resource_publish_revoke", "/api/mini/my-resources/{resource_id}/revoke")
register_resource_action("match_intent_edit", "/api/mini/match-intents/{resource_id}/edit", "patch")


@mini_tier("需企业管理员")
@app.patch("/api/mini/enterprise/profile")
async def update_enterprise_profile(
    user: Annotated[MiniUser, Depends(require_enterprise_admin)],
):
    return {"accepted": True, "org_id": str(user.org_id), "site_id": str(user.site_id)}
