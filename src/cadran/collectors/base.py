"""HTTP access shared by collectors: retries, pacing, call budget and explicit errors."""

import json
import logging
import random
import time
from collections.abc import Callable, Mapping
from typing import Any

import httpx

logger = logging.getLogger(__name__)

RETRYABLE_STATUSES = frozenset({500, 502, 503, 504})
MAX_RETRY_AFTER_S = 60.0
MAX_RESPONSE_BYTES = 200_000_000
"""Decompressed: far above any file read so far."""


class CollectorError(Exception):
    """Base of every expected acquisition failure."""

    code = "collector_error"


class SourceNotConfiguredError(CollectorError):
    """Credentials or authorisation are missing: nothing was requested."""

    code = "not_configured"


class PermissionMissingError(SourceNotConfiguredError):
    """The contract of the source does not allow this use: nothing was requested."""

    code = "permission_missing"


class NotDueError(SourceNotConfiguredError):
    """The source was read recently enough: nothing was requested."""

    code = "not_due"


class QuotaExhaustedError(CollectorError):
    code = "quota_exhausted"


class AccessDeniedError(CollectorError):
    """The source refuses access. CADRAN stops there and never works around it."""

    code = "access_denied"


class SourceTimeoutError(CollectorError):
    code = "timeout"


class SourceUnavailableError(CollectorError):
    code = "source_unavailable"


class HttpStatusError(CollectorError):
    code = "http_error"


class MalformedResponseError(CollectorError):
    code = "malformed_response"


class SuspiciousBatchError(CollectorError):
    """The answer is well formed, but its content cannot be right: nothing of it is stored."""

    code = "suspicious_batch"


class StaleFeedError(CollectorError):
    """The file supplied is too old to stand for the present state of a stock."""

    code = "stale_feed"


class HttpFetcher:
    """Thin wrapper around ``httpx.Client``.

    Only timeouts, network failures and 5xx are retried, with exponential backoff. A 401 or 403
    is final. A 429 is retried only when the source gives a short ``Retry-After``.
    """

    def __init__(
        self,
        client: httpx.Client,
        *,
        max_retries: int = 3,
        min_interval_s: float = 1.0,
        max_calls: int | None = None,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._max_retries = max_retries
        self._min_interval_s = min_interval_s
        self._max_calls = max_calls
        self._sleep = sleep
        self._monotonic = monotonic
        self._last_call: float | None = None
        self.calls = 0

    def request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        auth: tuple[str, str] | None = None,
    ) -> httpx.Response:
        for attempt in range(self._max_retries + 1):
            last_attempt = attempt == self._max_retries
            self._pace()
            try:
                with self._client.stream(
                    method,
                    url,
                    params=params,
                    headers=headers,
                    data=data,
                    auth=auth if auth is not None else httpx.USE_CLIENT_DEFAULT,
                ) as answer:
                    response = _read(answer)
            except httpx.TimeoutException as error:
                if last_attempt:
                    raise SourceTimeoutError(f"no answer from {_host(url)} within the time limit") from error
                self._backoff(attempt, url, "timeout")
                continue
            except httpx.TransportError as error:
                if last_attempt:
                    raise SourceUnavailableError(f"{_host(url)} is unreachable: {error}") from error
                self._backoff(attempt, url, "transport")
                continue

            if response.is_success:
                return response
            self._handle_failure(response, url, attempt, last_attempt=last_attempt)
        raise AssertionError("unreachable")  # pragma: no cover

    def get_json(
        self,
        url: str,
        *,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Any:
        return parse_json(self.request("GET", url, params=params, headers=headers))

    def _handle_failure(self, response: httpx.Response, url: str, attempt: int, *, last_attempt: bool) -> None:
        """Raise the matching error, or wait and return when a retry is worthwhile."""
        status = response.status_code
        host = _host(url)
        if status in (401, 403):
            raise AccessDeniedError(f"{host} refused access (HTTP {status})")
        if status == 429:
            delay = _retry_after(response)
            if last_attempt or delay is None or delay > MAX_RETRY_AFTER_S:
                raise QuotaExhaustedError(f"{host} reports an exhausted quota (HTTP 429)")
            self._sleep(delay)
            return
        if status in RETRYABLE_STATUSES:
            if last_attempt:
                raise SourceUnavailableError(f"{host} is unavailable (HTTP {status})")
            self._backoff(attempt, url, f"http_{status}")
            return
        raise HttpStatusError(f"unexpected answer from {host} (HTTP {status})")

    def _pace(self) -> None:
        if self._max_calls is not None and self.calls >= self._max_calls:
            raise QuotaExhaustedError(f"local budget of {self._max_calls} calls reached for this run")
        if self._last_call is not None:
            remaining = self._min_interval_s - (self._monotonic() - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._last_call = self._monotonic()
        self.calls += 1

    def _backoff(self, attempt: int, url: str, reason: str) -> None:
        delay = 2.0**attempt + random.uniform(0, 0.5)  # noqa: S311 - jitter, not cryptography
        logger.warning("retry", extra={"host": _host(url), "reason": reason, "delay_s": round(delay, 2)})
        self._sleep(delay)


def _read(answer: httpx.Response) -> httpx.Response:
    """The whole answer, unless it outgrows the limit: a small compressed file can hide a huge one."""
    body = bytearray()
    for chunk in answer.iter_bytes():
        body += chunk
        if len(body) > MAX_RESPONSE_BYTES:
            limit = MAX_RESPONSE_BYTES // 1_000_000
            raise MalformedResponseError(f"{answer.url.host}: answer larger than {limit} MB")
    # The body is decompressed: these two headers no longer describe it.
    headers = [(k, v) for k, v in answer.headers.multi_items() if k not in ("content-encoding", "content-length")]
    return httpx.Response(answer.status_code, headers=headers, content=bytes(body), request=answer.request)


def parse_json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise MalformedResponseError(f"{response.url.host} did not return valid JSON") from error


def _host(url: str) -> str:
    return httpx.URL(url).host


def _retry_after(response: httpx.Response) -> float | None:
    """Only the delay form is used; an HTTP date is treated as absent."""
    value = response.headers.get("Retry-After", "")
    return float(value) if value.isdigit() else None
