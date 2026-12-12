#!/usr/bin/env python3
"""Local preview of the guide on http://localhost:$PORT (default 8765), plus POST /save-maps which writes maps.json
(the Google Maps stars and hours collected in the browser)."""
import http.server, json, os, pathlib, urllib.parse

ROOT = pathlib.Path(__file__).parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def do_POST(self):
        if self.path != "/save-maps":
            return self.send_error(404)
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        data = json.loads(urllib.parse.parse_qs(body)["data"][0])     # fails loudly on bad input
        f = ROOT / "maps.json"
        merged = {**(json.loads(f.read_text()) if f.exists() else {}), **data}
        f.write_text(json.dumps(merged, ensure_ascii=False, indent=1))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"saved {len(data)} places, {len(merged)} total".encode())


http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", 8765))), Handler).serve_forever()
