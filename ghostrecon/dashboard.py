"""Serve a read-only dashboard on IPv4 loopback."""
import argparse
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil

from .inventory import snapshot

STATIC = Path(__file__).with_name("static")
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/model.js": ("model.js", "text/javascript"),
    "/ghost.svg": ("ghost.svg", "image/svg+xml"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        port = self.server.server_port
        host = f"127.0.0.1:{port}" if port != 80 else "127.0.0.1"
        if self.headers.get("Host") != host:
            return self.reply(403, "text/plain", b"Use the local dashboard URL.")
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.reply(200, mime, (STATIC / name).read_bytes())
        if self.path != "/api/snapshot":
            return self.reply(404, "text/plain", b"Not found")
        if (self.headers.get("X-GhostRecon") != "dashboard"
                or self.headers.get("Origin", "http://" + host) != "http://" + host
                or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
            return self.reply(403, "text/plain", b"Open the dashboard first.")
        try:
            data = snapshot(server_port=port)
        except (psutil.Error, OSError, NotImplementedError):
            return self.reply(503, "application/json",
                              b'{"error":"Cannot read the OS listener table. Check local permissions."}')
        self.reply(200, "application/json", json.dumps(data).encode())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Local UI port (0 for automatic)")
    parser.add_argument("--no-browser", action="store_true", help="Print the URL only")
    parser.add_argument("--json", action="store_true", help="Print one snapshot and exit")
    args = parser.parse_args(argv)
    if args.json:
        try:
            print(json.dumps(snapshot(), indent=2))
        except (psutil.Error, OSError, NotImplementedError) as exc:
            parser.exit(1, f"Cannot read the OS listener table: {exc}\n")
        return
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        parser.exit(1, f"Cannot start dashboard: {exc}. Try --port 0.\n")
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"GhostRecon  {url}  (Ctrl+C to stop)", file=sys.stderr, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
