# Test report

- Runtime: Python 3.14.3, pytest 9.0.2, PostgreSQL 16.10.
- Result: **16 passed**, exit code 0.
- Coverage: 3 `/api/mini/me` token rejection cases returned 401; all 6 cross-enterprise resource classes returned 404; inconsistent org/site claims returned 401; verification/admin gates returned 403; guest catalog access and token-derived scoping passed; every declared route passed the tier scan.
- The only warning was Starlette's deprecation notice for using `httpx` with its current `TestClient`; it did not affect the test result.

## Route scan failure demonstration

The scan test temporarily registers `/api/mini/__unclassified_demo` without tier metadata, observes it in the scanner's failure list, and removes it in `finally`.

```text
route scan failure demo: unclassified=/api/mini/__unclassified_demo
```

## Final test output

```text
collected 16 items
16 passed, 1 warning in 0.98s
exit code: 0
```
