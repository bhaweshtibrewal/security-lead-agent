"""The callers against the invented app on 127.0.0.1. No other address is used and no sign-in is ever printed."""
import contextlib
import importlib.util
import io
import os
import pathlib
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "skills/security-lead-agent/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ec, app = load("eight_callers"), load("sample_app")
os.environ.update(T_OWNER="Cookie: session=ada-test-000001", T_OTHER="Cookie: session=bo-test-0000002", T_REMOVED="Cookie: session=cy-test-0000003", T_BAD="session=x", T_EMPTY="")
TWO = ("--as", "owner=T_OWNER", "--as", "other=T_OTHER")


def call(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = ec.main([*args, "--pause", "0", "--timeout", "3"])
    for secret in ("ada-test-000001", "bo-test-0000002", "ada(at)shop.example", "1,234.50"):
        assert secret not in out.getvalue(), "a value was printed: " + secret
    return code, out.getvalue()


def run(table, *people, server=None):
    srv = server or app.make()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "doors, mine.csv"
        f.write_bytes(table) if isinstance(table, bytes) else f.write_text(table, encoding="utf-8")
        try:
            return call(f"http://127.0.0.1:{srv.server_address[1]}", str(f), *(people or TWO))
        finally:
            srv.shutdown()
            srv.server_close()


def test_sample_finds_all_four_mistakes():
    code, out = run((SCRIPTS / "sample-doors.csv").read_text(), *TWO, "--as", "removed=T_REMOVED")
    assert code == 1 and "6 of 8 doors tried as 5 callers: 7 LEAK at 3 doors, 1 CRASH." in out, out
    for words in ("LEAK   /api/invoices/inv_1001: other and removed", "LEAK   /api/team/files: removed gets", "other, removed, nobody, broken gets exactly",
                  "CRASH  /api/me/export: broken", "DELETE /api/invoices/inv_1001: not sent", "put the id of a record"):
        assert words in out, words + "\n" + out


def test_right_doors_are_quiet_and_limits_are_named():
    code, out = run("path\n/api/invoices\n")
    assert code == 0 and "0 LEAK" in out and "these callers: removed, guest, key" in out, out


def test_one_row_without_a_header_and_excel_utf16():
    assert run("/api/invoices/inv_1001\n")[0] == 1
    assert run("Path,Allowed\n/api/prices,all\n".encode("utf-16"))[0] == 0


def test_owner_refused_proves_nothing():
    code, out = run("path\n/api/invoices/inv_9999\n")
    assert code == 2 and "a refusal proves nothing" in out and "Nothing is proven" in out, out


def test_only_owner_text_with_a_comma():
    code, out = run('path,only_owner\n/api/invoices/inv_1001,"1,234.50"\n')
    assert code == 1 and "text that only the owner" in out, out


def test_bad_input():
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "d.csv"
        for text in ("", "name,when\na,2026-12-31\n", "path\n"):
            f.write_text(text)
            assert call("http://127.0.0.1:9", str(f), *TWO)[0] == 2, text
        f.write_text("path\n/x\n")
        assert call("http://127.0.0.1:9", "missing.csv", *TWO)[0] == 2
        for people in (("--as", "other=T_OTHER"), ("--as", "owner=T_BAD"), ("--as", "owner=T_EMPTY"), ("--as", "owner=T_OWNER", "--as", "other=T_OWNER")):
            assert call("http://127.0.0.1:9", str(f), *people)[0] == 2, people
        for site in ("http://app.example", "https://app.example/path", "app.example"):
            assert call(site, str(f), *TWO)[0] == 2, site


def test_same_page_for_everything_and_an_empty_list():
    class Spa(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = b"[]" if self.path == "/api/list" else b"<html>the same shell for all</html>"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    code, out = run("path\n/anything\n/api/list\n", server=ThreadingHTTPServer(("127.0.0.1", 0), Spa))
    assert code == 0 and "page of an unknown address" in out and "holds no id or address" in out, out


def test_ids_inside_another_answer():
    mine, theirs = b'{"items": [{"invoiceId": 1234567, "at": "2026-12-31"}]}', b'{"all": [{"invoiceId": 1234567}, {"invoiceId": 7654321}]}'
    assert ec.judge((200, mine, ""), (200, theirs, ""), "", b"", set())[0] == "LEAK"
    assert ec.judge((200, mine, ""), (200, b'{"all": [{"invoiceId": 12345678}]}', ""), "", b"", set())[0] == "other"
    assert ec.judge((200, mine, ""), (302, b"", ""), "", b"", set())[0] == "no"
    assert ec.judge((200, mine, ""), (429, b"", ""), "", b"", set())[0] == "?"
