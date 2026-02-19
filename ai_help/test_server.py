#!/usr/bin/env python3
"""Minimal HTTP server for testing sb2d socket programs.

Responds to any GET request with a short message and closes the connection.
Uses HTTP/1.0 with Connection: close for simplicity.

Usage: python3 ai_help/test_server.py [port]
Default port: 18080
"""
import http.server
import sys


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = b"hello from sb2d test server\n"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18080
    server = http.server.HTTPServer(("127.0.0.1", port), Handler)
    print(f"Listening on 127.0.0.1:{port}")
    server.serve_forever()
