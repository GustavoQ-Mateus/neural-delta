import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from email.message import Message
from http.client import HTTPException, HTTPResponse
from typing import IO, Final
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, OpenerDirector, Request, build_opener

import structlog

USER_AGENT: Final = "data-fetch/1.0"
CHUNK_BYTES = 64 * 1024
RETRIED_STATUSES = frozenset({429, 500, 502, 503, 504})
NOT_FOUND = 404
JITTER_FRACTION = 0.5
RETRIED_CODES = frozenset({"timeout", "network", "incomplete_response"})

logger: structlog.typing.FilteringBoundLogger = structlog.get_logger()


class DownloadError(Exception):
    def __init__(self, code: str, file: str, detail: str = "") -> None:
        super().__init__(f"download of {file} refused: {code} {detail}".rstrip())
        self.code = code
        self.file = file
        self.detail = detail

    @property
    def is_temporary(self) -> bool:
        return self.code in RETRIED_CODES or (self.code == "http_status" and int(self.detail) in RETRIED_STATUSES)


@dataclass(frozen=True, slots=True)
class DownloadPolicy:
    allowed_origins: frozenset[str]
    timeout_seconds: float = 30.0
    deadline_seconds: float = 60.0
    maximum_bytes: int = 5 * 1024 * 1024
    attempts: int = 3
    first_backoff_seconds: float = 2.0
    minimum_interval_seconds: float = 2.0


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


class _AllowedRedirects(HTTPRedirectHandler):
    def __init__(self, allowed_origins: frozenset[str]) -> None:
        self.allowed_origins = allowed_origins

    def redirect_request(
        self, req: Request, fp: IO[bytes], code: int, msg: str, headers: Message, newurl: str
    ) -> Request | None:
        if origin_of(newurl) not in self.allowed_origins:
            raise _RedirectRefusedError
        return super().redirect_request(req, fp, code, msg, headers, newurl)  # pyright: ignore[reportArgumentType]


class _RedirectRefusedError(Exception):
    pass


class Downloader:
    def __init__(
        self,
        policy: DownloadPolicy,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        jitter: Callable[[], float] = random.random,
    ) -> None:
        self._policy = policy
        self._clock = clock
        self._sleep = sleep
        self._jitter = jitter
        self._opener: OpenerDirector = build_opener(_AllowedRedirects(policy.allowed_origins))
        self._last_request: float | None = None

    def get(self, url: str, *, file: str) -> bytes:
        if origin_of(url) not in self._policy.allowed_origins:
            raise DownloadError("host_refused", file)
        attempt = 1
        while True:
            self._wait_for_turn()
            try:
                return self._request(url, file)
            except DownloadError as error:
                if not error.is_temporary or attempt >= self._policy.attempts:
                    raise
                delay = self._policy.first_backoff_seconds * 2 ** (attempt - 1)
                delay *= 1 + JITTER_FRACTION * self._jitter()
                logger.warning("download_retried", file=file, attempt=attempt, code=error.code, wait_seconds=delay)
                self._sleep(delay)
                attempt += 1

    def _wait_for_turn(self) -> None:
        if self._last_request is not None:
            remaining = self._policy.minimum_interval_seconds - (self._clock() - self._last_request)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request = self._clock()

    def _request(self, url: str, file: str) -> bytes:
        deadline = self._clock() + self._policy.deadline_seconds
        request = Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with self._opener.open(request, timeout=self._policy.timeout_seconds) as response:
                return self._read(response, file, deadline)
        except _RedirectRefusedError:
            raise DownloadError("redirect_refused", file) from None
        except HTTPError as error:
            error.close()
            if error.code == NOT_FOUND:
                raise DownloadError("no_results", file) from None
            raise DownloadError("http_status", file, str(error.code)) from None
        except URLError as error:
            code = "timeout" if isinstance(error.reason, TimeoutError) else "network"
            raise DownloadError(code, file) from None
        except TimeoutError:
            raise DownloadError("timeout", file) from None
        except HTTPException, OSError, ValueError:
            raise DownloadError("network", file) from None

    def _read(self, response: HTTPResponse, file: str, deadline: float) -> bytes:
        maximum = self._policy.maximum_bytes
        declared = response.headers.get("Content-Length")
        if declared is not None and int(declared) > maximum:
            raise DownloadError("response_too_large", file)
        body = bytearray()
        while chunk := response.read1(CHUNK_BYTES):
            body.extend(chunk)
            if len(body) > maximum:
                raise DownloadError("response_too_large", file)
            if self._clock() > deadline:
                raise DownloadError("timeout", file)
        if declared is not None and len(body) != int(declared):
            raise DownloadError("incomplete_response", file)
        if not body:
            raise DownloadError("empty_response", file)
        return bytes(body)
