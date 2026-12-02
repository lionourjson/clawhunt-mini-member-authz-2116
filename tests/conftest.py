import os
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.dependencies.mini_auth import JWT_ALGORITHM, JWT_SECRET
from app.main import app
from app.models import ScopedResource, Site

ORG_A, ORG_B = uuid4(), uuid4()
SITE_A, SITE_B = uuid4(), uuid4()
RESOURCE_IDS = [uuid4() for _ in range(6)]
OWN_CHANGE_REQUEST_ID = uuid4()
RESOURCE_KINDS = [
    "resource_edit",
    "resource_unpublish",
    "match_intent_revoke",
    "enterprise_change_request_revoke",
    "resource_publish_revoke",
    "match_intent_edit",
]


@pytest.fixture()
def test_context():
    test_database_url = os.getenv("TEST_DATABASE_URL")
    if test_database_url:
        test_engine = create_engine(test_database_url, pool_pre_ping=True)
    else:
        test_engine = create_engine(
            "sqlite+pysqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    with TestSession() as session:
        session.add_all([Site(id=SITE_A, org_id=ORG_A), Site(id=SITE_B, org_id=ORG_B)])
        session.add_all([
            ScopedResource(
                id=resource_id,
                kind=kind,
                org_id=ORG_B,
                site_id=SITE_B,
                owner_id="member-b",
            )
            for resource_id, kind in zip(RESOURCE_IDS, RESOURCE_KINDS)
        ])
        session.add(
            ScopedResource(
                id=OWN_CHANGE_REQUEST_ID,
                kind="enterprise_change_request_revoke",
                org_id=ORG_A,
                site_id=SITE_A,
                owner_id="member-a",
            )
        )
        session.commit()

    def override_session():
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


def issue_token(*, org=ORG_A, site=SITE_A, typ="mini", auth_status="verified", role="member", exp=None, secret=JWT_SECRET):
    import time

    return jwt.encode(
        {
            "sub": "member-a",
            "typ": typ,
            "org_id": str(org),
            "site_id": str(site),
            "auth_status": auth_status,
            "enterprise_role": role,
            "exp": exp if exp is not None else int(time.time()) + 3600,
        },
        secret,
        algorithm=JWT_ALGORITHM,
    )


@pytest.fixture()
def mini_token():
    return issue_token()
