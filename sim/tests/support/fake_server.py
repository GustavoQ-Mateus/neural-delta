import threading
import time
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True)
class Reply:
    body: bytes = b""
    status: int = 200
    headers: tuple[tuple[str, str], ...] = ()
    delay_seconds: float = 0.0
    declared_length: int | None = None


@dataclass
class FakeServer:
    replies: dict[str, list[Reply]] = field(default_factory=dict[str, list[Reply]])
    requests: list[str] = field(default_factory=list[str])
    user_agents: list[str] = field(default_factory=list[str])
    url: str = ""

    def serve(self, name: str, *replies: Reply) -> None:
        self.replies[name] = list(replies)

    def next_reply(self, name: str) -> Reply:
        waiting = self.replies.get(name)
        if not waiting:
            return Reply(status=404, body=b'{"detail":"No results found."}')
        return waiting.pop(0) if len(waiting) > 1 else waiting[0]


def reply_name(target: str, replies: dict[str, list[Reply]]) -> str:
    parts = urlsplit(target)
    path, last = parts.path, parts.path.rsplit("/", 1)[-1]
    of_car = f"{last}:{parse_qs(parts.query).get('driver_number', [''])[0]}"
    if of_car in replies:
        return of_car
    if path.startswith("/track/tracks/"):
        return "centerline"
    if path.startswith("/track/racelines/"):
        return "raceline"
    return last


def _handler(server: FakeServer) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            server.requests.append(self.path)
            server.user_agents.append(self.headers.get("User-Agent", ""))
            reply = server.next_reply(reply_name(self.path, server.replies))
            time.sleep(reply.delay_seconds)
            try:
                self.send_response(reply.status)
                for name, value in reply.headers:
                    self.send_header(name, value)
                length = len(reply.body) if reply.declared_length is None else reply.declared_length
                self.send_header("Content-Length", str(length))
                self.end_headers()
                self.wfile.write(reply.body)
            except ConnectionError:
                return

        def log_message(self, format: str, *args: Any) -> None:
            return

    return Handler


@contextmanager
def running_server() -> Generator[FakeServer]:
    server = FakeServer()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _handler(server))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    server.url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        yield server
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()
