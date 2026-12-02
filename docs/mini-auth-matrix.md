# Mini API route authorization matrix

Routes are classified by the `__mini_tier__` endpoint metadata. `tests/test_route_tier_scan.py` scans every FastAPI route under `/api/mini/` and fails when a route has no recognized tier. Catalog and write operations that depend on upstream business services are explicit response stubs; see the README integration notes.

| Tier | Method | Route | Behavior / dependency |
|---|---|---|---|
| 公开 | GET | `/api/mini/home` | Home catalog stub |
| 公开 | GET | `/api/mini/resources` | Public resource list stub |
| 公开 | GET | `/api/mini/resources/{resource_id}` | Public detail stub; absent item returns 404 |
| 公开 | GET | `/api/mini/map` | Public map stub |
| 需登录 | GET | `/api/mini/me` | `get_mini_user` |
| 需登录 | GET | `/api/mini/verification` | `get_mini_user` |
| 需认证 | POST | `/api/mini/resources` | `require_verified` |
| 需认证 | POST | `/api/mini/match-intents` | `require_verified` |
| 需认证 | GET | `/api/mini/my-resources` | `require_verified`; query constrained by token org/site and subject |
| 需认证 | PATCH | `/api/mini/resources/{resource_id}/edit` | `require_verified`; scoped resource lookup |
| 需认证 | DELETE | `/api/mini/resources/{resource_id}/unpublish` | `require_verified`; scoped resource lookup |
| 需认证 | DELETE | `/api/mini/match-intents/{resource_id}/revoke` | `require_verified`; scoped resource lookup |
| 需企业管理员 | DELETE | `/api/mini/enterprise/change-requests/{resource_id}/revoke` | `require_enterprise_admin`; scoped resource lookup |
| 需认证 | DELETE | `/api/mini/my-resources/{resource_id}/revoke` | `require_verified`; scoped resource lookup |
| 需认证 | PATCH | `/api/mini/match-intents/{resource_id}/edit` | `require_verified`; scoped resource lookup |
| 需企业管理员 | PATCH | `/api/mini/enterprise/profile` | `require_enterprise_admin` |

## Authentication rules

- `get_mini_user` accepts signed JWTs with `typ=mini`, requires expiration and identity/scope claims, validates the site belongs to the claimed organization, and returns 401 for expired, invalid-signature, staff, malformed, or inconsistent tokens.
- `require_verified` returns HTTP 403 with business code `NEED_VERIFIED` unless `auth_status=verified`.
- `require_enterprise_admin` returns HTTP 403 unless `enterprise_role=admin`.
- Resource lookups use `scoped_statement`, which adds both `org_id` and `site_id` predicates from the authenticated token. Missing and out-of-scope records both return 404.
- Public catalog endpoints currently use interface stubs because catalog integration is outside this work item.
