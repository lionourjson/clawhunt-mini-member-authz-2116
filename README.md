# Mini member authorization

FastAPI dependencies and scoped resource lookup stubs for the mini member API. Python 3.11 or newer is required. Runtime configuration is read from environment variables:

- `MINI_JWT_SECRET`: HS256 signing secret; the built-in fallback is for local development only.
- `DATABASE_URL`: SQLAlchemy URL. Defaults to a local SQLite file; PostgreSQL works with the psycopg driver in `requirements.txt`.

## Run

```sh
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The application creates the two stub tables on startup. Production deployments should provision the schema through the owning service's migration process.

## Test

```sh
pytest tests/test_mini_authz.py tests/test_route_tier_scan.py -v
```

The suite covers expired, invalid-signature, and staff-token 401 responses on `/api/mini/me`; six cross-enterprise resource IDs return the same 404; inconsistent organization/site claims return 401; verified/admin gates return 403 as required; token-derived query scoping ignores a caller-supplied organization parameter; and the route scanner detects a temporarily registered unclassified route. The recorded run and scanner demonstration are in `docs/test-report.md`.

## S2-IAM integration point

`get_mini_user` is the seam for the S2-IAM access-token verifier and identity/role claims. Keep its output contract (`sub`, `typ=mini`, `org_id`, `site_id`, `auth_status`, `enterprise_role`) or adapt the claim mapping there. Replace the local `Site` ownership lookup with the authoritative S2-IAM scope service when integrated. Set `MINI_JWT_SECRET` through deployment environment configuration; never use the development fallback outside local development.

The catalog, resource creation, match-intent creation, and enterprise profile write operations are interface stubs. Scoped mutation endpoints operate on the included SQLAlchemy stub table so the cross-tenant not-found behavior is exercised without upstream services.
