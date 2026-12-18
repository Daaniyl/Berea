"""A small stand-in for OpenLP's HTTP API v2, close enough to test the client and presenter.

It mimics the behaviour checked against real OpenLP in phase 0: book names match the
*beginning* of stored names (every matching book is used), "live"/"add" answer 204 even
for nonsense, a bare number after a list separator is a verse only if the item before
had verses, and separators are configurable.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DEFAULT_BOOKS = [  # stored name, osis, chapters
    ("1. Mose", "Gen", 50), ("Psalm", "Ps", 150), ("Johannes", "John", 21), ("Römer", "Rom", 16),
    ("1. Korinther", "1Cor", 16), ("Epheser", "Eph", 6), ("Philipper", "Phil", 4), ("Philemon", "Phlm", 1),
]
VERSES = 30


class FakeOpenLP:
    def __init__(self, books=DEFAULT_BOOKS, bibles=("Luther 2017", "Elberfelder"), password=None,
                 verse=":", rng="-", lst=",", verses=VERSES):
        self.books, self.bibles, self.selected = list(books), list(bibles), bibles[0]
        self.password = password
        self.sep_v, self.sep_r, self.sep_l = verse, rng, lst
        self.verses = verses
        self.live_calls, self.add_calls, self.searches = [], [], []
        self.live = {}
        self.fail_live = False
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()

    # ---------------------------------------------------------------- bible logic

    def text(self, query):
        m = re.match(r"^\s*(\d*[^\d]+?)\s*(\d.*)$", query)
        if not m:
            return None
        name, rest = m.group(1).strip(), m.group(2)
        books = [b for b in self.books if b[0].lower().startswith(name.lower())]
        if not books:
            return None
        out = []
        for _stored, osis, chapters in books:
            out += self._ranges(osis, chapters, rest)
        return " ".join(out) or None

    def _ranges(self, osis, chapters, rest):
        v, r, sep_l = map(re.escape, (self.sep_v, self.sep_r, self.sep_l))
        item = rf"(\d+)(?:{v}(\d+))?(?:{r}(?:(?:(\d+){v})?(\d+))?|({r}))?"
        verses, prev_had_verse, chapter = [], False, None
        for part in re.split(sep_l, rest):
            mm = re.fullmatch(r"\s*" + item + r"\s*", part)
            if not mm:
                return []
            a, b, to_ch, to_v, open_end = mm.groups()
            if b is None and prev_had_verse:          # "3:16,18" – 18 is a verse of chapter 3
                a, b = chapter, a
            ch = int(a)
            if not 1 <= ch <= chapters:
                continue
            chapter = ch
            if b is None:
                verses += [(ch, x) for x in range(1, self.verses + 1)]
                prev_had_verse = False
                continue
            start = int(b)
            prev_had_verse = True
            if open_end or (part.rstrip().endswith(self.sep_r)):
                end_ch, end_v = ch, self.verses
            elif to_v is not None:
                end_ch, end_v = (int(to_ch) if to_ch else ch), int(to_v)
            else:
                end_ch, end_v = ch, start
            for c in range(ch, end_ch + 1):
                lo = start if c == ch else 1
                hi = min(end_v if c == end_ch else self.verses, self.verses)
                verses += [(c, x) for x in range(lo, hi + 1)]
        return [f"[{osis} {c}:{x}]" for c, x in verses]

    # ---------------------------------------------------------------- HTTP

    def _handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, code, data=None):
                body = json.dumps(data).encode() if data is not None else b""
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _authorized(self):
                return fake.password is None or self.headers.get("Authorization") == "tok-123"

            def do_GET(self):
                url = urlparse(self.path)
                if url.path == "/api/v2/core/system":
                    return self._send(200, {"api_version": 2, "api_revision": 7,
                                            "login_required": fake.password is not None})
                if url.path == "/api/v2/plugins/bibles/search-options":
                    return self._send(200, [{"name": "primary bible", "list": fake.bibles,
                                             "selected": fake.selected}])
                if url.path == "/api/v2/plugins/bibles/search":
                    if not self._authorized():
                        return self._send(401)
                    q = parse_qs(url.query).get("text", [""])[0]
                    fake.searches.append(q)
                    t = fake.text(q)
                    return self._send(200, [[q, t]] if t else [])
                if url.path == "/api/v2/controller/live-items":
                    return self._send(200, fake.live)
                return self._send(404)

            def do_POST(self):
                url = urlparse(self.path)
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"null")
                if url.path == "/api/v2/core/login":
                    ok = data.get("username") == "openlp" and data.get("password") == fake.password
                    return self._send(200, {"token": "tok-123"}) if ok else self._send(401)
                if not self._authorized():
                    return self._send(401)
                if url.path == "/api/v2/plugins/bibles/search-options":
                    fake.selected = data["value"]
                    return self._send(204)
                if url.path == "/api/v2/plugins/bibles/live":
                    if fake.fail_live:
                        return self._send(500)
                    fake.live_calls.append(data["id"])
                    fake.live = {"name": "bibles", "title": data["id"]}
                    return self._send(204)
                if url.path == "/api/v2/plugins/bibles/add":
                    fake.add_calls.append(data["id"])
                    return self._send(204)
                return self._send(404)

        return Handler
