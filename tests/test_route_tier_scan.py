from fastapi.routing import APIRoute

from app.main import app


def find_untiered_mini_routes():
    return [
        route.path
        for route in app.routes
        if isinstance(route, APIRoute)
        and route.path.startswith("/api/mini/")
        and getattr(route.endpoint, "__mini_tier__", None)
        not in {"公开", "需登录", "需认证", "需企业管理员"}
    ]


def test_every_mini_route_has_declared_tier():
    assert find_untiered_mini_routes() == []


def test_scanner_fails_when_undeclared_mini_route_is_added():
    async def deliberately_unclassified():
        return {"demo": True}

    app.add_api_route(
        "/api/mini/__unclassified_demo",
        deliberately_unclassified,
        methods=["GET"],
    )
    try:
        assert find_untiered_mini_routes() == ["/api/mini/__unclassified_demo"]
        print("route scan failure demo: unclassified=/api/mini/__unclassified_demo")
    finally:
        app.router.routes[:] = [
            route for route in app.router.routes
            if route.path != "/api/mini/__unclassified_demo"
        ]
