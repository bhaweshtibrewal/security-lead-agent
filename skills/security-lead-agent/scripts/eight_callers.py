#!/usr/bin/env python3
"""Knock on every door of your own app as up to eight kinds of caller, and see who gets in.

  export OWNER='Cookie: session=...'   OTHER='Cookie: session=...'
  python3 eight_callers.py https://staging.your-app.example doors.csv --as owner=OWNER --as other=OTHER

This script uses the network. It talks to the ONE address you name and sends GET requests only: it reads, it never changes.
Use it on your own app, on staging and with test accounts. Each --as gives a caller and the NAME of the environment variable
that holds its whole header line ("Cookie: ..." or "Authorization: Bearer ..."). Values and answers are never printed or saved.

owner is needed: a refusal only proves something when the owner gets in. nobody (no sign-in) and broken (the owner's sign-in
with its end changed) are added by themselves. Others you may add: other, removed, guest, pending, signed-out, key.

doors.csv: a column path, such as /api/invoices/inv_1001, with the id of a record of the OWNER. Optional columns: method (only GET
is sent, the rest is listed), allowed (callers that may come in besides the owner, or "all") and only_owner (a text that only the
owner may ever see). An answer that everybody may read needs "all" under allowed: without it the owner's exact answer in other
hands is a LEAK, or a LOOK when no id or personal field was seen in it. Standard library only.
Exit codes: 0 nobody got in who should not, 1 somebody did or got the owner's exact answer, 2 nothing was tested.
"""
from __future__ import annotations

import argparse
import csv
import html
import http.client
import io
import ipaddress
import json
import os
import pathlib
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

CAP = 3_000_000
COLUMNS = {"path": ("path", "door", "url", "route", "endpoint"), "method": ("method", "verb"), "allowed": ("allowed", "may", "who"),
           "only_owner": ("only_owner", "only owner", "secret", "marker")}
ID_KEY = re.compile(r"(?:^|_)(?:id|ids|uuid|email|slug|number|phone|token|ref|reference)$", re.I)

PERSON_KEY = re.compile(r"(?:^|_)(?:name|firstname|lastname|surname|username|address|street|iban|account|balance|salary|birthday|birthdate|birth_date|dob|mail|mobile|"
                        r"owner|customer|user)$", re.I)


def clean(text):
    """Text from a file or an answer on the screen: no control codes, no invisible characters, not endless."""
    return "".join(c for c in str(text) if unicodedata.category(c) not in ("Cc", "Cf", "Cs"))[:300]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect)
DIRECT = urllib.request.build_opener(NoRedirect, urllib.request.ProxyHandler({}))  # for this machine: no proxy gets to see the sign-in


def local(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost" or host.endswith(".localhost")


def read_table(path):
    raw = pathlib.Path(path).read_bytes()
    for enc in ("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    rows = [r for r in csv.reader(io.StringIO(text, newline=None)) if any(c.strip() for c in r)]
    if not rows:
        raise ValueError(f"{path} is empty")
    head = [c.strip().lower().replace("-", "_") for c in rows[0]]
    where = {k: next((head.index(n) for n in names if n in head), None) for k, names in COLUMNS.items()}
    if where["path"] is None:
        if not rows[0][0].strip().startswith("/"):
            raise ValueError(f"{path} has no column named path")
        where, rows = {"path": 0, "method": None, "allowed": None, "only_owner": None}, [[]] + rows
    cell = lambda r, k: r[where[k]].strip() if where[k] is not None and where[k] < len(r) else ""
    return [{k: cell(r, k) for k in COLUMNS} for r in rows[1:]]


def get(url, header, timeout):
    """(status, body, error). Never follows a redirect. An answer longer than CAP comes back cut, with an error that says so."""
    req = urllib.request.Request(url, headers={"User-Agent": "eight-callers/1", "Accept": "application/json, text/html;q=0.5", **header})
    try:
        try:
            r = (DIRECT if local(urllib.parse.urlsplit(url).hostname or "") else OPEN).open(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            r = e
        with r:
            body = r.read(CAP + 1)
            return (r.code if isinstance(r, urllib.error.HTTPError) else r.status, body[:CAP],
                    f"the answer is longer than {CAP // 1_000_000} MB, only the start was read" if len(body) > CAP else "")
    except (OSError, ValueError, http.client.HTTPException) as e:
        return 0, b"", str(getattr(e, "reason", e))[:80]


def ids_in(body, short=False):
    """Values that point to one record or person, from a JSON answer: {value: field name}. A short number can stand anywhere
    by chance, so it only counts with short=True, for two answers that are the same. Then fields about a person count too."""
    found = {}

    def walk(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, re.sub(r"([a-z])([A-Z])", r"\1_\2", str(k)))
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif short and (ID_KEY.search(key) or PERSON_KEY.search(key)) and not isinstance(x, bool) and x not in (None, ""):
            found[str(x)] = key
        elif ID_KEY.search(key) and not isinstance(x, bool) and ((isinstance(x, str) and len(x) >= 6) or (isinstance(x, int) and abs(x) >= 10000)):
            found[str(x)] = key
    try:
        walk(json.loads(body))
    except (ValueError, RecursionError):
        pass
    return found


def holds(body, text):
    """Is the text in the answer, also as JSON (\\u00e9) or HTML (&#39;) writes it?"""
    said = body.decode("utf-8", "replace")
    plain = re.sub(r'(?:\\u[0-9a-fA-F]{4})+|\\["\\/]', lambda m: json.loads(f'"{m[0]}"'), said)
    return any(text in s for s in (said, plain, html.unescape(said)))


def seen_in(body, values):
    """Those of the values that stand in the answer as a whole word. One pass over the answer, not one for each value."""
    text = body.decode("utf-8", "replace")
    words = set(re.findall(r"[\w-]+", text)) | set(ids_in(body))
    edge = re.compile(r"[\w-]")

    def there(v):
        if v in words:
            return True
        parts = re.findall(r"[\w-]+", v)
        if parts == [v] or not all(p in words for p in parts):
            return False
        i = text.find(v)
        while i >= 0:
            if not edge.match(text[i - 1:i]) and not edge.match(text[i + len(v):i + len(v) + 1]):
                return True
            i = text.find(v, i + 1)
        return False
    return {v for v in values if there(v)}


def hollow(body):
    """An empty list or object, however deep: it tells nobody anything."""
    try:
        return not re.search(r'[^\s\[\]{},:]', re.sub(r'"(?:[^"\\]|\\.)*"\s*:(?: null)?', "", json.dumps(json.loads(body))))
    except (ValueError, RecursionError):
        return False


def break_end(key, value):
    """The same sign-in with its end changed. Of a Cookie line every cookie is changed: the last one may not be the session."""
    if key.lower() == "cookie":
        return ";".join(break_end("", c) for c in value.split(";"))
    return value[:-6] + "".join("A" if ch != "A" else "B" for ch in value[-6:])


def squash(body):
    return re.sub(rb"\s+", b" ", body).strip()


def judge(owner, theirs, marker, control, shared):
    """(verdict, why). The verdict is LEAK, no, crash, same, other or ? for not known."""
    status, body, error = theirs
    if not status:
        return "?", error or "no answer"
    if marker and holds(body, marker):  # also in the text of a refusal or a redirect
        return "LEAK", "sees the text that only the owner may see"
    if status == 429:
        return "?", "429, too many requests"
    if status >= 500:
        return "crash", f"{status} instead of a refusal"
    if status >= 300:
        return "no", str(status)
    if control and squash(body) == control:
        return "no", "gets the same page as for an address that does not exist"
    mine = {v: k for v, k in ids_in(owner[1]).items() if v not in shared}
    if squash(body) == squash(owner[1]):
        if mine:
            return "LEAK", "gets exactly the owner's answer"
        if hollow(owner[1]):
            return "other", "the same answer as the owner. It holds no id or address: fine if everybody may read it"
        fields = sorted({k for v, k in ids_in(owner[1], short=True).items() if v not in shared})
        if fields:
            return "LEAK", f"gets exactly the owner's answer (field{'' if len(fields) == 1 else 's'} {', '.join(fields)}). If everybody may read it, write all under allowed"
        return "same", "exactly the owner's answer. No id or personal field was seen in it. Read it: if everybody may see it, write all under allowed"
    seen = {v: mine[v] for v in seen_in(body, mine)}
    if seen:
        return "LEAK", f"sees {len(seen)} value{'' if len(seen) == 1 else 's'} from the owner's answer (field{'' if len(set(seen.values())) == 1 else 's'} {', '.join(sorted(set(seen.values())))})"
    if error:
        return "?", error
    return "other", "another answer. Its own data is fine, anything else is not"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="address of your own app, without a path")
    ap.add_argument("doors", help="CSV with a column path")
    ap.add_argument("--as", dest="callers", action="append", default=[], metavar="NAME=VARIABLE")
    ap.add_argument("--pause", type=float, default=0.1, help="seconds between two requests")
    ap.add_argument("--timeout", type=float, default=15)
    args = ap.parse_args(argv)
    try:
        p = urllib.parse.urlsplit(args.site)
        if p.scheme not in ("http", "https") or not p.hostname or p.path.strip("/") or p.query or p.password:
            raise ValueError("give the address of your app alone, such as https://staging.your-app.example")
        if p.scheme == "http" and not local(p.hostname):
            raise ValueError("http is only for this machine: a sign-in would travel in the open")
        site = f"{p.scheme}://{p.netloc}"
        who = {}
        for c in args.callers:
            name, _, var = c.partition("=")
            line = os.environ.get(var.strip(), "").strip()
            key, colon, value = line.partition(":")
            if not name or not re.fullmatch(r"\w+", var.strip()):  # not repeated here: somebody may have put the sign-in itself there
                raise ValueError("--as needs name=VARIABLE, with the NAME of an environment variable and not the sign-in itself")
            if not colon or not value.strip() or not re.fullmatch(r"[A-Za-z-]+", key.strip()):
                raise ValueError(f"the variable {var} for {name} is empty or not a whole header line, such as Cookie: session=...")
            if not re.fullmatch(r"[ -~]+", value.strip()):
                raise ValueError(f"the variable {var} for {name} holds a line break or another character that no header may hold. It must be one line")
            if name.strip().lower() in {*who, "nobody", "broken"}:
                raise ValueError(f"the caller {name.strip()} is there already (nobody and broken are added by themselves): each needs its own name")
            who[name.strip().lower()] = {key.strip(): value.strip()}
        if "owner" not in who:
            raise ValueError("--as owner=VARIABLE is needed: a refusal proves nothing when nobody gets in")
        if len({json.dumps(h) for h in who.values()}) < len(who):
            raise ValueError("two callers have the same sign-in: each needs its own test account")
        doors = read_table(args.doors)
        if not doors:
            raise ValueError(f"{args.doors} has no rows")
    except (OSError, ValueError, csv.Error) as e:
        print(f"NOT TESTED: {e}")
        return 2
    key, value = next(iter(who["owner"].items()))
    who["nobody"] = {}
    who["broken"] = {key: break_end(key, value)}
    names = ["owner"] + [n for n in who if n != "owner"]
    status, control, error = get(site + "/no-such-door-7391", {}, args.timeout)
    if not status:
        print(f"NOT TESTED: {site} does not answer ({clean(error)})")
        return 2
    control = squash(control) if status == 200 else b""
    wide = max(24, *(min(len(d["path"]), 46) for d in doors))
    print(f"{site}, GET only\n\n{'door':<{wide}}" + "".join(f"  {n[:9]:<9}" for n in names))
    notes, skipped, tested, leaks, crashes, same, open_doors = {}, [], 0, 0, 0, 0, set()

    def note(rank, word, path, who_, why):
        notes.setdefault((rank, word, path, why), []).append(who_)
    for d in doors:
        path, show = d["path"], clean(d["path"])[:46]
        if d["method"] and d["method"].upper() not in ("GET", "ANY"):
            skipped.append(f"{d['method'].upper()} {path}: not sent, it could change something. Write a test (references/probe-recipes.md)")
            continue
        if not path.startswith("/") or path.startswith("//"):
            skipped.append(f"{path}: not a path of this app")
            continue
        if re.search(r"[\[\]{}<>]|/:\w", path):
            skipped.append(f"{path}: put the id of a record of the owner in it")
            continue
        url = site + urllib.parse.quote(path, safe="/?&=%:,+@;~!$'()*")
        answers = {}
        for n in names:
            answers[n] = get(url, who[n], args.timeout)
            time.sleep(args.pause)
        own = answers["owner"]
        if own[0] == 200 and own[2]:
            skipped.append(f"{path}: {own[2]}, so the others can not be compared with it")
            continue
        if own[0] != 200 or (control and squash(own[1]) == control):
            skipped.append(f"{path}: the owner gets {own[0] or own[2]}" + (" and the page of an unknown address" if own[0] == 200 else "") + ", so a refusal proves nothing. Check the id and the sign-in")
            continue
        marker = d["only_owner"]
        if marker and not holds(own[1], marker):
            skipped.append(f"{path}: the text under only_owner is not in the owner's own answer, so it can catch nobody. Check how it is written")
            marker = ""
        allowed = {a.strip().lower() for a in re.split(r"[,;| ]+", d["allowed"]) if a.strip()}
        unknown = allowed - set(names) - {"all", "everybody", "public"}
        if unknown:
            note(3, "?", path, ", ".join(sorted(unknown)), "named in allowed, did not take part")
        shared = {str(v) for v in ids_in(control)}
        found = {n: judge(own, answers[n], marker, control, shared) for n in names[1:]}
        if all(verdict == "?" for verdict, _ in found.values()):
            skipped.append(f"{path}: no other caller got an answer ({found[names[1]][1]}). Try again later or with a longer --pause")
            continue
        tested += 1
        row = f"{show:<{wide}}  {'200':<9}"
        for n in names[1:]:
            verdict, why = found[n]
            fine = n in allowed or allowed & {"all", "everybody", "public"}
            if verdict in ("LEAK", "same", "other") and fine:
                row += f"  {'in, fine':<9}"
                continue
            row += f"  {verdict:<9}"
            if verdict == "LEAK":
                leaks += 1
                open_doors.add(path)
                note(0, "LEAK", path, n, why)
            elif verdict == "crash":
                crashes += 1
                note(1, "CRASH", path, n, "gets " + why)
            elif verdict == "same":
                same += 1
                note(2, "LOOK", path, n, "gets " + why)
            elif verdict == "other":
                note(2, "LOOK", path, n, "gets " + why)
            elif verdict == "?":
                note(3, "?", path, n, "not known, " + why)
            elif n not in ("nobody", "broken") and fine:
                note(2, "LOOK", path, n, "is allowed but gets " + why)
        print(row.rstrip())
    if notes:
        print()
        for (_, word, path, why), people in sorted(notes.items(), key=lambda x: x[0][:3]):
            print(f"  {word:<6} {clean(path)}: {clean(' and '.join(people) if len(people) < 3 else ', '.join(people))} {clean(why)}")
    if skipped:
        print("\nNOT TESTED\n  " + "\n  ".join(map(clean, skipped)))
    if not tested:
        print("\nNOT TESTED: there is no door that the owner got into and another caller got an answer from. Nothing is proven.")
        return 2
    print(f"\n{tested} of {len(doors)} doors tried as {len(names)} callers: {leaks} LEAK at {len(open_doors)} door{'' if len(open_doors) == 1 else 's'}, {crashes} CRASH." + (f" {same} time{'' if same == 1 else 's'} the owner's exact answer is still to be looked at." if same else ""))
    missing = [n for n in ("other", "removed", "guest", "key") if n not in names]
    print("Not seen: doors not in your list, writing (POST, PUT, DELETE), files and pictures" + (f" and these callers: {', '.join(missing)}." if missing else "."))
    return 1 if leaks or same else 0


if __name__ == "__main__":
    sys.exit(main())
