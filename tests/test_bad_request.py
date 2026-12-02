import asyncio

from sanic import Sanic


def test_bad_request_response(app: Sanic):
    lines = []

    app.get("/")(lambda x: ...)

    @app.listener("after_server_start")
    async def _request(sanic, loop):
        nonlocal lines
        connect = asyncio.open_connection("127.0.0.1", 42101)
        reader, writer = await connect
        writer.write(b"not http\r\n\r\n")
        while True:
            line = await reader.readline()
            if not line:
                break
            lines.append(line)
        app.stop()

    app.run(host="127.0.0.1", port=42101, debug=False, single_process=True)
    assert lines[0] == b"HTTP/1.1 400 Bad Request\r\n"
    assert b"Bad Request" in lines[-2]


def test_unparsable_request_target_response(app: Sanic):
    """A request-target that httptools cannot parse (like ``sip:nm``, sent
    by internet scanners) must still get a clean 400 response, not a
    dropped connection from a crash in error handling."""
    lines = []

    app.get("/")(lambda x: ...)

    @app.listener("after_server_start")
    async def _request(sanic, loop):
        nonlocal lines
        connect = asyncio.open_connection("127.0.0.1", 42101)
        reader, writer = await connect
        writer.write(b"GET sip:nm HTTP/1.1\r\nHost: localhost\r\n\r\n")
        while True:
            line = await reader.readline()
            if not line:
                break
            lines.append(line)
        app.stop()

    app.run(host="127.0.0.1", port=42101, debug=False, single_process=True)
    assert lines[0] == b"HTTP/1.1 400 Bad Request\r\n"
    assert b"Bad URL" in b"".join(lines)
