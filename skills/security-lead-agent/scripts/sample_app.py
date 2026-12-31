#!/usr/bin/env python3
"""An invented invoice app on this machine with four planted mistakes, to try eight_callers.py on. All data is made up.

  python3 sample_app.py        port 8795. The test sign-ins are printed.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PEOPLE = {"session=ada-test-000001": "ada", "session=bo-test-0000002": "bo", "session=cy-test-0000003": "cy"}  # cy was removed from Ada's team
INVOICES = [{"id": "inv_1001", "owner": "ada", "total": "1,234.50", "email": "ada(at)shop.example"},
            {"id": "inv_2002", "owner": "bo", "total": "80.00", "email": "bo(at)shop.example"}]


class App(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        me, path = PEOPLE.get(self.headers.get("Cookie", "")), self.path.split("?")[0]
        if path == "/api/prices":
            return self.reply(200, {"small": 12, "large": 36})
        if path == "/api/me/export":                                   # mistake: a sign-in it does not know crashes it
            if self.headers.get("Cookie") and not me:
                return self.reply(500, {"error": "KeyError"})
        if path == "/api/admin/totals":                                 # mistake: nobody is asked
            return self.reply(200, {"customers": 2, "newest_email": "ada(at)shop.example"})
        if not me:
            return self.reply(401, {"error": "sign in"})
        if path.startswith("/api/invoices/"):                           # mistake: signed in is enough
            row = next((i for i in INVOICES if i["id"] == path.split("/")[-1]), None)
            return self.reply(200, row) if row else self.reply(404, {"error": "not found"})
        if path == "/api/invoices":                                     # right: only your own
            return self.reply(200, [i for i in INVOICES if i["owner"] == me])
        if path == "/api/team/files":                                   # mistake: a removed member is still let in
            return self.reply(200, [{"file_id": "file_77310"}]) if me in ("ada", "cy") else self.reply(403, {"error": "no"})
        if path == "/api/me/export":
            return self.reply(200, {"account_id": f"acc_{me}_9", "rows": 1})
        self.reply(404, {"error": "not found"})


def make(port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), App)


if __name__ == "__main__":
    print("http://127.0.0.1:8795   made-up test sign-ins:\n" + "\n".join(f"export {n}='Cookie: {c}'" for n, c in zip(("OWNER", "OTHER", "REMOVED"), PEOPLE)), flush=True)
    try:
        make(8795).serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
