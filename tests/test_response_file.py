from datetime import datetime, timezone
from logging import INFO

import pytest

from sanic.compat import Header
from sanic.response.convenience import (
    file,
    file_stream,
    guess_content_type,
    validate_file,
)


@pytest.mark.parametrize(
    "ifmod,lastmod,expected",
    (
        ("Sat, 01 Apr 2023 00:00:00 GMT", 1672524000, None),
        (
            "Sat, 01 Apr 2023 00:00:00",
            1672524000,
            "converting if_modified_since",
        ),
        (
            "Sat, 01 Apr 2023 00:00:00 GMT",
            datetime(2023, 1, 1, 0, 0, 0),
            "converting last_modified",
        ),
        (
            "Sat, 01 Apr 2023 00:00:00",
            datetime(2023, 1, 1, 0, 0, 0),
            None,
        ),
        (
            "Sat, 01 Apr 2023 00:00:00 GMT",
            datetime(2023, 1, 1, 0, 0, 0).replace(tzinfo=timezone.utc),
            None,
        ),
        (
            "Sat, 01 Apr 2023 00:00:00",
            datetime(2023, 1, 1, 0, 0, 0).replace(tzinfo=timezone.utc),
            "converting if_modified_since",
        ),
    ),
)
@pytest.mark.asyncio
async def test_file_timestamp_validation(
    lastmod, ifmod, expected, caplog: pytest.LogCaptureFixture
):
    headers = Header([["If-Modified-Since", ifmod]])

    with caplog.at_level(INFO):
        response = await validate_file(headers, lastmod)
    assert response.status == 304
    records = caplog.records
    if not expected:
        assert len(records) == 0
    else:
        record = records[0]
        assert expected in record.message


@pytest.mark.parametrize(
    "file_path,expected",
    (
        ("test.html", "text/html; charset=utf-8"),
        ("test.txt", "text/plain; charset=utf-8"),
        ("test.css", "text/css; charset=utf-8"),
        ("test.js", "text/javascript; charset=utf-8"),
        ("test.csv", "text/csv; charset=utf-8"),
        ("test.xml", "application/xml"),
        # Fallback for unknown types
        ("test.file", "application/octet-stream"),
    ),
)
def test_guess_content_type(file_path, expected):
    """Test that guess_content_type correctly adds charset for text types."""
    result = guess_content_type(file_path)
    assert result == expected


def test_guess_content_type_with_custom_fallback():
    """Test that guess_content_type uses custom fallback for unknown types."""
    result = guess_content_type("no_extension", fallback="custom/type")
    assert result == "custom/type"


def test_guess_content_type_with_pathlib():
    """Test that guess_content_type works with pathlib Path objects."""
    from pathlib import Path

    result = guess_content_type(Path("test.html"))
    assert result == "text/html; charset=utf-8"


@pytest.mark.parametrize(
    "file_name,expected",
    (
        ("test.txt", "text/plain; charset=utf-8"),
        ("test.html", "text/html; charset=utf-8"),
        ("test.css", "text/css; charset=utf-8"),
        ("test.js", "text/javascript; charset=utf-8"),
        ("test.csv", "text/csv; charset=utf-8"),
        ("test.png", "image/png"),
        # Unknown extension falls back to text/plain with charset,
        # same as file()
        ("test.unknownxyz", "text/plain; charset=utf-8"),
    ),
)
@pytest.mark.asyncio
async def test_file_stream_content_type(tmp_path, file_name, expected):
    """file_stream() adds charset for text types, same as file()."""
    target = tmp_path / file_name
    target.write_bytes(b"hello world")
    assert (await file_stream(target)).content_type == expected
    assert (await file(target)).content_type == expected
