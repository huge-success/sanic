import sys

from multiprocessing import set_start_method
from unittest.mock import patch

import pytest

from sanic import Sanic


@pytest.mark.parametrize(
    "start_method,platform,expected",
    (
        (None, "linux", "spawn"),
        (None, "other", "spawn"),
        ("fork", "linux", "fork"),
        ("fork", "other", "fork"),
        ("forkserver", "linux", "forkserver"),
        ("forkserver", "other", "forkserver"),
        ("spawn", "linux", "spawn"),
        ("spawn", "other", "spawn"),
    ),
)
def test_get_context(start_method, platform, expected):
    if start_method:
        Sanic.start_method = start_method
    with patch("sys.platform", platform):
        assert Sanic._get_startup_method() == expected


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Only test on Linux"
)
def test_set_startup_catch():
    Sanic.START_METHOD_SET = False
    set_start_method("fork", force=True)
    Sanic.test_mode = False
    message = (
        "Start method 'spawn' was requested, but 'fork' was already set.\n"
        "For more information, see: https://sanic.dev/en/guide/running/manager.html#overcoming-a-coderuntimeerrorcode"
    )
    with pytest.raises(RuntimeError, match=message):
        Sanic._set_startup_method()
    Sanic.test_mode = True


def test_startup_listener_registration_is_idempotent(app):
    app._register_startup_listener([app])
    count = len(app.signal_router.routes)
    other = Sanic("secondary")
    for _ in range(5):
        app._register_startup_listener([app, other])
        assert len(app.signal_router.routes) == count

    handler = next(iter(app.signal_router.routes)).handler
    listener = handler.keywords["listener"]
    assert listener.keywords["apps"] == [app, other]


def test_repeated_sync_requests_keep_signal_routes_stable(app):
    from sanic import empty

    @app.get("/live")
    async def live(request):
        return empty()

    _, response = app.test_client.get("/live")
    assert response.status == 204
    count = len(app.signal_router.routes)
    for _ in range(5):
        _, response = app.test_client.get("/live")
        assert response.status == 204
        assert len(app.signal_router.routes) == count
