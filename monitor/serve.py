"""Serve the project folder so the dashboard can read runs/latest/status.json."""
import functools, http.server, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
http.server.ThreadingHTTPServer(("127.0.0.1", 8765), functools.partial(Quiet, directory=ROOT)).serve_forever()
