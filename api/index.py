from http.server import BaseHTTPRequestHandler
import json
import os
import sys
from urllib.parse import parse_qs, urlparse

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import nnnn  # noqa: E402

# Vercel filesystem is read-only outside /tmp
nnnn.CACHE_DIR = "/tmp/cache"
os.makedirs(nnnn.CACHE_DIR, exist_ok=True)


class handler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status_code=200):
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "public, max-age=120")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/").lower()
        qs = parse_qs(parsed.query)
        force = qs.get("refresh", ["0"])[0] == "1"

        if path in ("/api", "/api/all"):
            data = nnnn.fetch_all_parallel(force_refresh=force)
            self._send_json({
                "status": "ok",
                "endpoints": [f"/api/{s.lower()}" for s in nnnn.SERVERS],
                "data": data,
            })
            return

        if path.startswith("/api/"):
            req_server = path.replace("/api/", "").upper()
            if req_server in nnnn.SERVERS:
                result = nnnn.fetch_server_api_data(
                    req_server, nnnn.SERVERS[req_server], force_refresh=force
                )
                self._send_json(result)
                return

        self._send_json(
            {
                "status": "not_found",
                "available_routes": ["/api/all"] + [f"/api/{s.lower()}" for s in nnnn.SERVERS],
            },
            status_code=404,
        )
