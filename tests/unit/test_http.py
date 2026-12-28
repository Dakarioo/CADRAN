import httpx
import pytest

from cadran.collectors import base

URL = "https://source.invalid/data"
OK = httpx.Response(200, json={"ok": True})


def test_retries_a_temporary_failure_with_a_growing_delay(fetchers) -> None:
    http = fetchers(httpx.Response(503), httpx.ReadTimeout("slow"), OK)
    assert http.get_json(URL) == {"ok": True}
    assert http.calls == 3
    first, second = fetchers.pauses
    assert 1 <= first < 2 <= second < 3


@pytest.mark.parametrize(
    ("answer", "error", "calls"),
    [
        (httpx.ReadTimeout("slow"), base.SourceTimeoutError, 3),
        (httpx.ConnectError("no route"), base.SourceUnavailableError, 3),
        (httpx.Response(500), base.SourceUnavailableError, 3),
        (httpx.Response(401), base.AccessDeniedError, 1),
        (httpx.Response(403), base.AccessDeniedError, 1),
        (httpx.Response(404), base.HttpStatusError, 1),
        (httpx.Response(302), base.HttpStatusError, 1),
        (httpx.Response(429), base.QuotaExhaustedError, 1),
        (httpx.Response(429, headers={"Retry-After": "3600"}), base.QuotaExhaustedError, 1),
        (httpx.Response(429, headers={"Retry-After": "5"}), base.QuotaExhaustedError, 3),
        (httpx.Response(200, text="<html>"), base.MalformedResponseError, 1),
    ],
)
def test_failures_are_explicit(fetchers, answer, error: type[Exception], calls: int) -> None:
    http = fetchers(answer)
    with pytest.raises(error):
        http.get_json(URL)
    assert http.calls == calls


def test_waits_as_long_as_the_source_asks(fetchers) -> None:
    http = fetchers(httpx.Response(429, headers={"Retry-After": "7"}), OK)
    http.get_json(URL)
    assert fetchers.pauses == [7.0]


def test_stops_at_the_local_call_budget(fetchers) -> None:
    http = fetchers(OK, max_calls=2)
    http.get_json(URL)
    http.get_json(URL)
    with pytest.raises(base.QuotaExhaustedError, match="local budget"):
        http.get_json(URL)
    assert len(fetchers.requests) == 2


def test_spaces_out_the_requests(fetchers) -> None:
    http = fetchers(OK, min_interval_s=1.5, monotonic=iter([10.0, 10.5, 11.5]).__next__)
    http.get_json(URL)
    http.get_json(URL)
    assert fetchers.pauses == [1.0]
