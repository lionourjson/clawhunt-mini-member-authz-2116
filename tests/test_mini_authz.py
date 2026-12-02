import time

import pytest

from tests.conftest import (
    ORG_A,
    OWN_CHANGE_REQUEST_ID,
    RESOURCE_IDS,
    RESOURCE_KINDS,
    issue_token,
)


@pytest.mark.parametrize(
    "token",
    [
        issue_token(exp=int(time.time()) - 60),
        issue_token(secret="x" * 40),
        issue_token(typ="staff"),
    ],
    ids=["expired", "bad-signature", "staff-token"],
)
def test_me_rejects_expired_bad_signature_and_staff_tokens(test_context, token):
    response = test_context.get("/api/mini/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


@pytest.mark.parametrize("kind,resource_id", zip(RESOURCE_KINDS, RESOURCE_IDS))
def test_enterprise_a_cannot_access_enterprise_b_resource_ids(test_context, mini_token, kind, resource_id):
    paths = {
        "resource_edit": ("patch", f"/api/mini/resources/{resource_id}/edit"),
        "resource_unpublish": ("delete", f"/api/mini/resources/{resource_id}/unpublish"),
        "match_intent_revoke": ("delete", f"/api/mini/match-intents/{resource_id}/revoke"),
        "enterprise_change_request_revoke": ("delete", f"/api/mini/enterprise/change-requests/{resource_id}/revoke"),
        "resource_publish_revoke": ("delete", f"/api/mini/my-resources/{resource_id}/revoke"),
        "match_intent_edit": ("patch", f"/api/mini/match-intents/{resource_id}/edit"),
    }
    method, path = paths[kind]
    response = test_context.request(method, path, headers={"Authorization": f"Bearer {mini_token}"})
    assert response.status_code == 404
    assert response.json()["detail"] == "NOT_FOUND"


def test_cross_org_site_claim_pair_is_unauthorized(test_context):
    token = issue_token(org=ORG_A, site=RESOURCE_IDS[0])
    response = test_context.get("/api/mini/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_unverified_and_non_admin_dependencies_return_403(test_context):
    unverified = issue_token(auth_status="pending")
    response = test_context.post(
        "/api/mini/resources", headers={"Authorization": f"Bearer {unverified}"}
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "NEED_VERIFIED"

    member = issue_token(role="member")
    response = test_context.patch(
        "/api/mini/enterprise/profile", headers={"Authorization": f"Bearer {member}"}
    )
    assert response.status_code == 403


def test_in_scope_enterprise_change_requires_admin_role(test_context, mini_token):
    response = test_context.delete(
        f"/api/mini/enterprise/change-requests/{OWN_CHANGE_REQUEST_ID}/revoke",
        headers={"Authorization": f"Bearer {mini_token}"},
    )
    assert response.status_code == 403


def test_public_catalog_routes_allow_guest_access(test_context):
    assert test_context.get("/api/mini/home").status_code == 200
    assert test_context.get("/api/mini/resources").status_code == 200
    assert test_context.get("/api/mini/map").status_code == 200


def test_query_scope_comes_from_token_and_ignores_request_org_parameter(test_context):
    token = issue_token()
    response = test_context.get(
        "/api/mini/my-resources?org_id=" + str(ORG_A),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json() == {"items": [str(OWN_CHANGE_REQUEST_ID)]}
