import os
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Site


@dataclass(frozen=True)
class MiniUser:
    subject: str
    org_id: UUID
    site_id: UUID
    auth_status: str
    enterprise_role: str


_bearer = HTTPBearer(auto_error=False)
JWT_SECRET = os.getenv("MINI_JWT_SECRET", "development-only-secret-change-me-32-bytes")
JWT_ALGORITHM = "HS256"


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="INVALID_MINI_TOKEN",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_mini_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[Session, Depends(get_session)],
) -> MiniUser:
    if credentials is None:
        raise _unauthorized()
    try:
        claims = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub", "typ", "org_id", "site_id"]},
        )
        if claims["typ"] != "mini":
            raise _unauthorized()
        org_id = UUID(claims["org_id"])
        site_id = UUID(claims["site_id"])
        site_org = session.scalar(select(Site.org_id).where(Site.id == site_id))
        if site_org is None or site_org != org_id:
            raise _unauthorized()
        auth_status = claims.get("auth_status", "unverified")
        enterprise_role = claims.get("enterprise_role", "member")
        if not all(isinstance(value, str) for value in (auth_status, enterprise_role)):
            raise _unauthorized()
        return MiniUser(
            subject=str(claims["sub"]),
            org_id=org_id,
            site_id=site_id,
            auth_status=auth_status,
            enterprise_role=enterprise_role,
        )
    except HTTPException:
        raise
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise _unauthorized() from None


async def require_verified(
    user: Annotated[MiniUser, Depends(get_mini_user)],
) -> MiniUser:
    if user.auth_status != "verified":
        raise HTTPException(status_code=403, detail={"code": "NEED_VERIFIED"})
    return user


async def require_enterprise_admin(
    user: Annotated[MiniUser, Depends(get_mini_user)],
) -> MiniUser:
    if user.enterprise_role != "admin":
        raise HTTPException(status_code=403, detail="ENTERPRISE_ADMIN_REQUIRED")
    return user
