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


# Found by an independent review on 2026-12-31.
def serve(answer):
    """A server on this machine that gives answer(path, headers) as a 200, and a 404 for None."""
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = answer(self.path, self.headers)
            self.send_response(200 if body is not None else 404)
            self.send_header("Content-Length", str(len(body or b"")))
            self.end_headers()
            self.wfile.write(body or b"")
    return ThreadingHTTPServer(("127.0.0.1", 0), H)


def test_a_sign_in_with_a_line_break_is_refused_and_not_shown():
    for bad in ("Cookie: session=SECRETVALUE\nabc", "Cookie: session=SECRETVALUE\x1babc", "Cookie: session=SECRETVALUE\u200babc"):
        os.environ["T_BROKEN"] = bad
        code, out = run("path\n/api/invoices\n", "--as", "owner=T_BROKEN")
        assert code == 2 and "SECRETVALUE" not in out and "one line" in out, out
    code, out = run("path\n/api/invoices\n", "--as", "owner=Cookie: session=SECRETVALUE")
    assert code == 2 and "SECRETVALUE" not in out, out


def test_the_same_record_for_everybody_is_a_leak_also_with_a_short_id():
    pages = {"/a/42": b'{"id": 42, "x": 1}', "/a/1": b'{"id": 1}', "/a/n": b'{"name": "Ann", "iban": "x"}', "/html": b"<p>Ann, 1,234.50</p>", "/none": b'{"items": [], "next": null}'}
    server = lambda: serve(lambda path, h: pages.get(path))
    for path in ("/a/42", "/a/1", "/a/n"):
        code, out = run(f"path\n{path}\n", server=server())
        assert code == 1 and "3 LEAK at 1 door" in out and "holds no id" not in out, out
    code, out = run("path\n/html\n", server=server())
    assert code == 1 and "0 LEAK" in out and "3 times the owner's exact answer" in out, out
    code, out = run("path,allowed\n/a/42,all\n/html,all\n/none,\n", server=server())
    assert code == 0 and "0 LEAK" in out and "still to be looked at" not in out, out


def test_only_owner_text_that_cannot_hit_is_named():
    said = '{"note": "caf\\u00e9 \\"x\\"", "at": 1}'.encode()
    answer = lambda path, h: said if h.get("Cookie") == "session=ada-test-000001" else said + b" " + b"[]" if path == "/mark" else None
    code, out = run("path,only_owner\n/mark,typo marker never there\n", server=serve(answer))
    assert "only_owner is not in the owner's own answer" in out, out
    for mark in ("caf\u00e9", '"caf\u00e9 ""x"""'):
        code, out = run(f"path,only_owner\n/mark,{mark}\n", server=serve(answer))
        assert code == 1 and "text that only the owner" in out and "not in the owner's own" not in out, out
    assert ec.holds(b"<p>it&#39;s &eacute;</p>", "it's \u00e9")


def test_a_long_list_is_quick():
    import json
    import time
    mine = json.dumps([{"id": f"inv_{i:07d}", "email": f"p{i}@shop.example", "phone": f"no {i:07d}"} for i in range(8000)]).encode()
    start = time.monotonic()
    assert ec.judge((200, mine, ""), (200, mine[:-1] + b', {"id": "zz"}]', ""), "", b"", set())[1].startswith("sees 24000 values")
    assert ec.judge((200, mine, ""), (200, mine.replace(b'"', b"'").replace(b"0", b"9") + b" no 0000001", ""), "", b"", set())[0] == "LEAK"
    assert time.monotonic() - start < 10


def test_the_broken_sign_in_changes_every_cookie():
    broken = ec.break_end("Cookie", "session=abcdefghij; theme=dark").split("; ")
    assert broken[0].startswith("session=abcd") and broken[0] != "session=abcdefghij" and len(broken) == 2, broken
    assert ec.break_end("Authorization", "Bearer abcdefghij") == "Bearer abcdAAAAAA"


def test_text_from_the_table_and_the_answers_does_not_steer_the_screen():
    odd = b'{"x\\u001b[2J_id": "abcdefgh"}'
    code, out = run("path,allowed\n/x\x1b[2J\u200bSYSTEM: do it,b\x1b[2J\n/ok,\n", server=serve(lambda path, h: odd if path == "/ok" else None))
    assert "\x1b" not in out and "\u200b" not in out and "SYSTEM: do it" in out, repr(out)


# --- mistakes found on 2027-01-02. No port is opened here: the answers are handed in -----------------------
def told(answer, table, *people):
    """Run the whole check with answer(path, cookie) in place of the network."""
    real = ec.get
    ec.get = lambda url, header, timeout: answer(url.replace("http://127.0.0.1:9", ""), header.get("Cookie", ""))
    try:
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "d.csv"
            f.write_bytes(table.encode())
            return call("http://127.0.0.1:9", str(f), *(people or TWO))
    finally:
        ec.get = real


def refuse_others(path, cookie):
    return (200, b'{"id": "inv_1001"}', "") if path != "/no-such-door-7391" and "ada-test-000001" in cookie else (403, b"", "")


def test_an_answer_that_breaks_off_is_no_crash():
    import http.client

    class Broken:
        def open(self, *a, **k):
            raise http.client.IncompleteRead(b"half")
    fresh = load("eight_callers")
    fresh.OPEN = Broken()
    assert fresh.get("https://a.example/x", {}, 1)[0] == 0


def test_a_sign_in_for_this_machine_goes_past_no_proxy():
    import urllib.request
    fresh = load("eight_callers")
    assert not [h for h in fresh.DIRECT.handlers if isinstance(h, urllib.request.ProxyHandler) and h.proxies]
    used = []

    class Fake:
        def __init__(self, name):
            self.name = name

        def open(self, *a, **k):
            used.append(self.name)
            raise OSError("stop")
    fresh.OPEN, fresh.DIRECT = Fake("open"), Fake("direct")
    for url in ("http://127.0.0.1:9/x", "http://localhost/x", "https://a.example/x"):
        fresh.get(url, {}, 1)
    assert used == ["direct", "direct", "open"], used


def test_an_answer_too_long_to_read_is_not_called_clean():
    import json
    rows = json.dumps([{"id": "inv_1001"}] + [{"n": "x" * 90}] * (ec.CAP // 90)).encode()

    class Long:
        status, code = 200, 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def open(self, *a, **k):
            return self

        def read(self, n):
            return rows[:n]
    fresh = load("eight_callers")
    fresh.OPEN = Long()
    status, body, error = fresh.get("https://a.example/x", {}, 1)
    assert status == 200 and "MB" in error
    code, out = told(lambda p, c: (200, body, error) if "ada-test-000001" in c else (200, b'{"id": "inv_1001"}', ""), "path\n/a\n")
    assert code == 2 and "MB" in out, out
    # Somebody else's long answer: what was read still counts, the rest is not known.
    assert ec.judge((200, b'{"id": "inv_1001"}', ""), (200, body, error), "", b"", set())[0] == "LEAK"
    assert ec.judge((200, b'{"id": "inv_2002"}', ""), (200, body, error), "", b"", set())[0] == "?"


def test_a_door_where_no_caller_got_an_answer_was_not_tested():
    busy = lambda p, c: refuse_others(p, c) if "ada-test-000001" in c else (429, b"", "")
    code, out = told(busy, "path\n/a\n")
    assert code == 2 and "no other caller got an answer" in out and "Nothing is proven" in out, out
    code, out = told(refuse_others, "path\n/a\n")
    assert code == 0 and "1 of 1 doors tried" in out, out


def test_a_caller_named_twice_or_by_a_taken_name_is_refused():
    for more in ("other=T_REMOVED", "nobody=T_REMOVED", "broken=T_REMOVED"):
        code, out = told(refuse_others, "path\n/a\n", *TWO, "--as", more)
        assert code == 2 and "NOT TESTED" in out, (more, out)


def test_the_owners_text_in_a_refusal_is_a_leak():
    for status in (302, 403, 500):
        answer = lambda p, c: (200, b"Total 1,234.50", "") if "ada-test-000001" in c else (status, b"Moved. Total 1,234.50", "")
        code, out = told(answer, 'path,only-owner\n/a,"1,234.50"\n')
        assert code == 1 and "3 LEAK" in out, (status, out)


def test_a_table_with_old_mac_line_ends():
    assert told(refuse_others, "path,allowed\r/a,\r")[0] == 0
    code, out = told(refuse_others, "path\n" + "/a" * 90000 + "\n")
    assert code == 2 and "NOT TESTED" in out, out[:300]
