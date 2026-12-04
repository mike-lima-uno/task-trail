"""Tiny local HTTP server: serves the app and a JSON API over the store.

Standard library only. Binds to 127.0.0.1 so nothing is exposed to the network.
"""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .store import Store, ValidationError

APP_DIR = Path(__file__).resolve().parent.parent / "app"
STATIC = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/style.css": "style.css",
    "/i18n.js": "i18n.js",
}
MAX_BODY = 64 * 1024


def make_handler(store: Store, port: int):
    """Build a request handler class bound to ``store`` and ``port``."""
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "TaskTrail"

        def log_message(self, fmt, *args):  # quieter console
            if not str(args[1] if len(args) > 1 else "").startswith("2"):
                super().log_message(fmt, *args)

        # ---------- helpers ----------
        def _send(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, obj) -> None:
            self._send(
                status,
                json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                "application/json; charset=utf-8",
            )

        def _host_ok(self) -> bool:
            # Blocks DNS rebinding: only requests addressed to localhost
            # are served.
            if self.headers.get("Host") in allowed_hosts:
                return True
            self._json(HTTPStatus.FORBIDDEN, {"error": "bad host"})
            return False

        def _body(self) -> dict | None:
            # Requiring JSON blocks cross-site form posts, which cannot
            # set this content type.
            if not self.headers.get("Content-Type", "").startswith(
                "application/json"
            ):
                self._json(
                    HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                    {"error": "send application/json"},
                )
                return None
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                self._json(
                    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                    {"error": "body too large"},
                )
                return None
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._json(HTTPStatus.BAD_REQUEST, {"error": "invalid JSON"})
                return None
            if not isinstance(data, dict):
                self._json(
                    HTTPStatus.BAD_REQUEST, {"error": "expected a JSON object"}
                )
                return None
            return data

        # ---------- routes ----------
        def do_GET(self):
            if not self._host_ok():
                return
            path = urlsplit(self.path).path
            if path == "/api/data":
                try:
                    return self._json(HTTPStatus.OK, store.snapshot())
                except ValidationError as exc:
                    return self._json(
                        HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)}
                    )
            name = STATIC.get(path)
            if not name:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
            self._send(
                HTTPStatus.OK,
                (APP_DIR / name).read_bytes(),
                f"{ctype}; charset=utf-8",
            )

        def do_POST(self):
            if not self._host_ok():
                return
            if urlsplit(self.path).path != "/api/tasks":
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            data = self._body()
            if data is None:
                return
            try:
                self._json(HTTPStatus.CREATED, store.create(data))
            except ValidationError as exc:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

        def do_PATCH(self):
            if not self._host_ok():
                return
            path = urlsplit(self.path).path
            if not path.startswith("/api/tasks/"):
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            data = self._body()
            if data is None:
                return
            task_id = unquote(path.removeprefix("/api/tasks/"))
            try:
                self._json(HTTPStatus.OK, store.update(task_id, data))
            except KeyError:
                self._json(
                    HTTPStatus.NOT_FOUND, {"error": f"no task {task_id}"}
                )
            except ValidationError as exc:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return Handler


def make_server(store: Store, port: int = 8765) -> ThreadingHTTPServer:
    """Bind to localhost. ``port=0`` picks a free port (used by the tests)."""
    server = ThreadingHTTPServer(("127.0.0.1", port), BaseHTTPRequestHandler)
    server.RequestHandlerClass = make_handler(store, server.server_address[1])
    return server
