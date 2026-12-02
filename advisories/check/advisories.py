#!/usr/bin/env python3
"""Gotenberg's security advisories, checked against a Marqius Kern program: the nine tests of Marqius
Kern's own suite (tests/kern.py) that cover the seven gaps found on 1 December 2026, and two cases that
were defended without a test.

    python3 advisories.py --bin /usr/bin/marqius-kern

Each test starts the server on this machine's loopback, on a port of its own, and talks to it as
Gotenberg's clients do. The tests and the helpers they use are copied from tests/kern.py of Marqius
Kern 0.12.20 (commit 30289eb) with their conditions unchanged; here a failure's message prints
readable values (not the bytes of a PDF), each request's result is printed as a note, the server is
stopped by force when it does not stop within 10 seconds, and memory is read as the process's own
peak (VmHWM in /proc) on Linux. Needs Python 3 and poppler (pdfinfo, pdftotext). Linux or macOS.
See README.md beside this file for how to run it inside Marqius Kern's own images.
"""
import argparse
import http.client
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
import zlib
from pathlib import Path

BIN = Path("/usr/bin/marqius-kern")
CMD = [str(BIN)]
TMP = Path(tempfile.mkdtemp(prefix="kern-advisories-"))
WINDOWS = os.name == "nt"
ETC_PASSWD = "file:///etc/passwd"


class Skip(Exception):
    pass


def note(text):
    """What a request got, printed under the test's name."""
    print(f"      {text}", flush=True)


def short(body):
    """An answer's body as one short line: its first characters (anything not printable as a dot),
    and its size when it is longer."""
    head = body[:110].decode("utf-8", "replace") if isinstance(body, bytes) else str(body)[:110]
    head = "".join(c if c.isprintable() else "." for c in head)
    return head if len(body) <= 110 else f"{head}... ({len(body)} bytes)"


def need(tool):
    p = shutil.which(tool)
    if not p:
        raise Skip(f"{tool} is not installed")
    return p

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

class Server:
    """The Marqius Kern server on a port of its own, with these flags and variables."""

    def __init__(self, *flags, env=None):
        self.port = free_port()
        self.log = TMP / f"server-{self.port}.log"
        # (its [SYSTEM] lines, as Gotenberg prints its own)
        self.out = TMP / f"server-{self.port}.out"
        self.proc = subprocess.Popen([*CMD, "serve", f"--api-port={self.port}", "--log-format=json", *flags], stdout=open(self.out, "w"), stderr=open(self.log, "w"),
                                     env={**os.environ, "MARQIUS_HOST": "127.0.0.1", **(env or {})},
                                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if WINDOWS else 0)
        for _ in range(200):
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                    return
            except OSError:
                if self.proc.poll() is not None:
                    raise AssertionError(f"the server ended: {self.log.read_text()}")
                time.sleep(0.05)
        raise AssertionError("the server did not start")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            # (still at work on a request after 10 seconds: stopped by force)
            self.proc.kill()
            self.proc.wait()

    def request(self, method, path, body=b"", headers=None, chunked=False):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
        if chunked:
            c.putrequest(method, path)
            for k, v in (headers or {}).items():
                c.putheader(k, v)
            c.putheader("Transfer-Encoding", "chunked")
            c.endheaders()
            for i in range(0, len(body), 1000):
                part = body[i:i + 1000]
                c.send(f"{len(part):x}\r\n".encode() + part + b"\r\n")
            c.send(b"0\r\n\r\n")
        else:
            c.request(method, path, body=body, headers=headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, data

    def form(self, path, files=(), fields=None, headers=None, chunked=False):
        """A multipart form: files as (name, bytes), fields as a dict."""
        b = uuid.uuid4().hex
        out = io.BytesIO()
        for k, v in (fields or {}).items():
            out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        for name, data in files:
            out.write(f'--{b}\r\nContent-Disposition: form-data; name="files"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
        out.write(f"--{b}--\r\n".encode())
        return self.request("POST", path, out.getvalue(), {"Content-Type": f"multipart/form-data; boundary={b}", **(headers or {})}, chunked=chunked)

    def parts(self, path, parts, headers=None):
        """A multipart form in this order: (field, value) for a field, (field, name, bytes) for a
        file; a field may come more than once, as Gotenberg's repeated stamp fields do."""
        b = uuid.uuid4().hex
        out = io.BytesIO()
        for p in parts:
            if len(p) == 2:
                out.write(f'--{b}\r\nContent-Disposition: form-data; name="{p[0]}"\r\n\r\n{p[1]}\r\n'.encode())
            else:
                out.write(f'--{b}\r\nContent-Disposition: form-data; name="{p[0]}"; filename="{p[1]}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + p[2] + b"\r\n")
        out.write(f"--{b}--\r\n".encode())
        return self.request("POST", path, out.getvalue(), {"Content-Type": f"multipart/form-data; boundary={b}", **(headers or {})})

class Hooks:
    """A server on this machine's loopback that hands out files (/static/<name>, named in a
    Content-Disposition, as Gotenberg's test server hands them) and takes webhooks (/webhook,
    /webhook/error): what it was asked for and what it was sent."""

    def __init__(self, files):
        import http.server
        import threading
        self.got, self.sent = [], []
        hooks = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                hooks.got.append((self.path, self.headers))
                name = self.path.rsplit("/", 1)[-1]
                body = files.get(name)
                self.send_response(200 if body is not None else 404)
                if body is not None:
                    self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                self.send_header("Content-Length", str(len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                hooks.sent.append((self.command, self.path, self.headers, body))
                self.send_response(200)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"OK")

            do_PUT = do_PATCH = do_POST

            def log_message(self, *a):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def wait(self, n, seconds=60):
        end = time.time() + seconds
        while len(self.sent) < n and time.time() < end:
            time.sleep(0.05)
        return self.sent[n - 1] if len(self.sent) >= n else None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.server.shutdown()

class Redirects:
    """A web site on this machine's loopback whose /to?<address> redirects there (302), and whose
    other pages are a short page of their own."""

    def __init__(self):
        import http.server
        import threading

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith("/to?"):
                    self.send_response(302)
                    self.send_header("Location", self.path[4:])
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = b"<html><head><title>Landed</title></head><body><p>Landed here</p></body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.server.shutdown()

def pdf_text(data):
    p = TMP / f"{uuid.uuid4().hex}.pdf"
    p.write_bytes(data)
    return subprocess.run([need("pdftotext"), "-layout", str(p), "-"], capture_output=True, text=True).stdout

def pdf_info(data):
    p = TMP / f"{uuid.uuid4().hex}.pdf"
    p.write_bytes(data)
    out = subprocess.run([need("pdfinfo"), str(p)], capture_output=True, text=True).stdout
    return dict((k.strip(), v.strip()) for k, v in (l.split(":", 1) for l in out.splitlines() if ":" in l))


def peak_memory(proc, during):
    """What `during()` gives, and the most memory the process held up to its end: on Linux the
    process's own peak resident memory (VmHWM in /proc/<pid>/status, since it started), else ps
    every 20 ms. Skipped when neither can be read."""
    status = Path(f"/proc/{proc.pid}/status")
    if status.exists():
        def hwm():
            for line in status.read_text().splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
            raise Skip("no VmHWM in /proc")
        hwm()
        result = during()
        return result, hwm()
    import threading
    ps = need("ps")
    peak, done = [0], threading.Event()

    def watch():
        while not done.is_set():
            out = subprocess.run([ps, "-o", "rss=", "-p", str(proc.pid)], capture_output=True, text=True).stdout.strip()
            if out.isdigit():
                peak[0] = max(peak[0], int(out) * 1024)
            done.wait(0.02)

    t = threading.Thread(target=watch, daemon=True)
    t.start()
    try:
        result = during()
    finally:
        done.set()
        t.join()
    if not peak[0]:
        raise Skip("the process's memory could not be read")
    return result, peak[0]


def run_length_zeros(n):
    """RunLength's packing of n zero bytes (runs of 128), with its end."""
    whole, rest = divmod(n, 128)
    out = b"\x81\x00" * whole
    if rest:
        out += bytes([257 - rest if rest > 1 else 0, 0])
    return out + b"\x80"


def pdf_carrying(files):
    """A one-page PDF carrying files under /EmbeddedFiles: each (name, packed bytes, its filters as
    PDF writes them)."""
    b, at = bytearray(b"%PDF-1.7\n"), []

    def obj(body):
        at.append(len(b))
        b.extend(f"{len(at)} 0 obj\n".encode() + body + b"\nendobj\n")

    names = b" ".join(b"(" + n.encode() + b") " + f"{4 + 2 * i} 0 R".encode() for i, (n, _, _) in enumerate(files))
    obj(b"<< /Type /Catalog /Pages 2 0 R /Names << /EmbeddedFiles << /Names [" + names + b"] >> >> >>")
    obj(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    obj(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>")
    for i, (n, packed, filters) in enumerate(files):
        obj(f"<< /Type /Filespec /F ({n}) /UF ({n}) /EF << /F {5 + 2 * i} 0 R >> >>".encode())
        obj(f"<< /Type /EmbeddedFile /Filter {filters} /Length {len(packed)} >>\nstream\n".encode() + packed + b"\nendstream")
    table = len(b)
    b.extend(f"xref\n0 {len(at) + 1}\n0000000000 65535 f \n".encode())
    for a in at:
        b.extend(f"{a:010d} 00000 n \n".encode())
    b.extend(f"trailer\n<< /Size {len(at) + 1} /Root 1 0 R >>\nstartxref\n{table}\n%%EOF\n".encode())
    return bytes(b)


def test_special_purpose_addresses_are_refused_as_gotenberg_lists_them():
    # GHSA-frhv-f8pq-h8g2 and GHSA-86m8-88fq-xfxp: with a *-deny-private-ips switch on, every block of
    # IANA's special-purpose registries Gotenberg 8.40.0 refuses is refused here, before any
    # connection (documentation, the 6to4 relays, IETF assignments, Teredo, NAT64's local prefix,
    # discard, segment routing), with the old site-local block, and 127.0.0.1 written in octal or
    # as one number
    with Server(env={"API_DOWNLOAD_FROM_DENY_PRIVATE_IPS": "true", "WEBHOOK_DENY_PRIVATE_IPS": "true"}) as s, Hooks({"a.pdf": b"%PDF-1.4"}) as h:
        hosts = ["192.0.2.1", "198.51.100.7", "203.0.113.9", "192.88.99.1", "[2001::1]", "[2001:2::1]", "[2001:db8::1]", "[64:ff9b:1::a00:1]",
                 "[100::1]", "[100:0:0:1::1]", "[3fff::1]", "[5f00::1]", "[fec0::1]", "[FEC0::1]", f"0177.0.0.1:{h.port}", f"2130706433:{h.port}"]
        for host in hosts:
            t = time.time()
            code, _, body = s.form("/forms/pdfengines/merge", fields={"downloadFrom": f'[{{"url":"http://{host}/static/a.pdf"}}]'})
            note(f"downloadFrom http://{host}/static/a.pdf: {code} {short(body)} in {time.time() - t:.2f} s")
            assert (code, body) == (403, b"Forbidden") and time.time() - t < 5, (host, code, short(body), round(time.time() - t, 1))
        code, _, body = s.form("/forms/chromium/convert/html", [("index.html", b"<p>x</p>")], headers={"Gotenberg-Webhook-Url": "http://[2001:db8::1]/webhook", "Gotenberg-Webhook-Error-Url": "http://203.0.113.9/error"})
        note(f"webhook to http://[2001:db8::1]/webhook: {code} {short(body)}")
        assert (code, body) == (403, b"Forbidden"), (code, short(body))
        assert h.got == [], h.got
    log = s.log.read_text()
    assert "'http://127.0.0.1:%d/static/a.pdf' targets a non-public address" % h.port in log and "'http://[2001:db8::1]/static/a.pdf' targets a non-public address" in log, log[-2000:]

def test_address_lists_match_the_address_it_leads_to():
    # GHSA-5q7p-7jgv-ww56 and GHSA-5353-8cwj-gfcj: the lists match the address as Gotenberg
    # normalises it (scheme and host in lower case, no user name), its host the one the connection
    # goes to: a deny-list cannot be stepped round with HTTP://, user@ or an octal host, and an
    # allow-list match (which skips the internal-address check) cannot be had with trusted@host
    with Hooks({"a.pdf": b"%PDF-1.4", "page.html": b"<html><body><p>Fetched</p></body></html>", "x.png": b"\x89PNG"}) as h:
        env = {"API_DOWNLOAD_FROM_DENY_LIST": "^https?://169\\.254\\.,^https?://127\\.", "WEBHOOK_DENY_LIST": "^https?://169\\.254\\."}
        with Server(env=env) as s:
            for url in ("HTTP://169.254.169.254/latest/meta-data/", "http://a@169.254.169.254/", f"HTTP://127.0.0.1:{h.port}/static/a.pdf",
                        f"http://a@127.0.0.1:{h.port}/static/a.pdf", f"http://user:pw@0177.0.0.1:{h.port}/static/a.pdf"):
                t = time.time()
                code, _, body = s.form("/forms/pdfengines/merge", fields={"downloadFrom": f'[{{"url":"{url}"}}]'})
                note(f"downloadFrom {url} (deny-list ^https?://169\\.254\\., ^https?://127\\.): {code} {short(body)} in {time.time() - t:.2f} s")
                assert (code, body) == (403, b"Forbidden") and time.time() - t < 5, (url, code, short(body))
            for url in ("HTTP://169.254.169.254/hook", "http://a@169.254.169.254/hook"):
                code, _, body = s.form("/forms/chromium/convert/html", [("index.html", b"<p>x</p>")], headers={"Gotenberg-Webhook-Url": url, "Gotenberg-Webhook-Error-Url": url})
                note(f"webhook to {url} (deny-list ^https?://169\\.254\\.): {code} {short(body)}")
                assert (code, body) == (403, b"Forbidden"), (url, code, short(body))
            assert h.got == [], h.got
        log = s.log.read_text()
        assert "'http://169.254.169.254/latest/meta-data/' matches the expression from the denied list" in log and "pw@" not in log, log[-2000:]
        # trusted.example.com@127.0.0.1 is 127.0.0.1, which the allow-list does not name
        env = {"API_DOWNLOAD_FROM_ALLOW_LIST": "^http://trusted\\.example\\.com", "API_DOWNLOAD_FROM_DENY_PRIVATE_IPS": "true",
               "WEBHOOK_ALLOW_LIST": "^http://trusted\\.example\\.com", "WEBHOOK_DENY_PRIVATE_IPS": "true"}
        with Server(env=env) as s:
            code, _, body = s.form("/forms/pdfengines/merge", fields={"downloadFrom": f'[{{"url":"http://trusted.example.com@127.0.0.1:{h.port}/static/a.pdf"}}]'})
            note(f"downloadFrom http://trusted.example.com@127.0.0.1:{h.port}/static/a.pdf (allow-list ^http://trusted\\.example\\.com, private addresses denied): {code} {short(body)}")
            assert (code, body) == (403, b"Forbidden"), (code, short(body))
            hook = f"http://trusted.example.com@127.0.0.1:{h.port}/webhook"
            code, _, body = s.form("/forms/chromium/convert/html", [("index.html", b"<p>x</p>")], headers={"Gotenberg-Webhook-Url": hook, "Gotenberg-Webhook-Error-Url": hook})
            note(f"webhook to {hook} (the same lists): {code} {short(body)}")
            assert (code, body) == (403, b"Forbidden"), (code, short(body))
            assert h.got == [] and h.sent == [], (h.got, h.sent)
        assert f"'http://127.0.0.1:{h.port}/static/a.pdf' does not match any expression from the allowed list" in s.log.read_text()
        # the Chromium routes: the page itself, and a file it draws
        with Server(env={"CHROMIUM_DENY_LIST": "^https?://127\\."}) as s:
            code, _, body = s.form("/forms/chromium/convert/url", fields={"url": f"HTTP://u@127.0.0.1:{h.port}/static/page.html"})
            note(f"URL route, HTTP://u@127.0.0.1:{h.port}/static/page.html (deny-list ^https?://127\\.): {code} {short(body)}")
            assert (code, body) == (403, b"Forbidden"), (code, short(body))
            page = f'<html><body><p>Drawn</p><img src="http://a@127.0.0.1:{h.port}/static/x.png"><img src="HTTP://127.0.0.1:{h.port}/static/x.png"></body></html>'
            code, _, pdf = s.form("/forms/chromium/convert/html", [("index.html", page.encode())])
            note(f"HTML page drawing http://a@127.0.0.1:{h.port}/static/x.png: {code}, files asked of the test server: {len(h.got)}")
            assert code == 200 and "Drawn" in pdf_text(pdf), code
            assert h.got == [], h.got
        assert f"'http://127.0.0.1:{h.port}/static/x.png' matches the expression from the denied list" in s.log.read_text()

def test_a_form_of_twenty_thousand_files_of_one_name_is_answered_within_the_time_limit():
    # GHSA-46q8-5hgc-jxxj: naming many files of one name cost the square (8.x) or the cube (9.x) of
    # their number, before the request's time limit applied; now each name is found at once, and the
    # time limit is looked at before each part
    files = [("a.pdf", b"not a PDF")] * 20_000
    with Server(env={"API_TIMEOUT": "20s"}) as s:
        for path in ("/forms/pdfengines/merge", "/forms/pdf/merge"):
            t = time.time()
            try:
                code, _, body = s.form(path, files)
            except TimeoutError as e:
                note(f"{path}, 20,000 parts named a.pdf: no answer within 120 s")
                raise AssertionError((path, "no answer within 120 s")) from e
            took = time.time() - t
            note(f"{path}, 20,000 parts named a.pdf: {code} in {took:.1f} s (API_TIMEOUT 20s)")
            assert code == 400 and took < 20, (path, code, round(took, 1), short(body))

def test_a_split_span_that_names_the_pages_over_and_over_is_refused_at_once():
    # GHSA-46q8-5hgc-jxxj: qpdf's page ranges list a page each time it is named; "1-z" written
    # 40,000 times over 2 pages would list 80,000 pages. Refused (400) before any page is listed; a
    # few copies of a page, as qpdf makes them, are still made
    with Server() as s:
        _, _, pdf = s.form("/forms/chromium/convert/html", [("index.html", b"<p>One</p><p style='page-break-before: always'>Two</p>")])
        assert pdf_info(pdf)["Pages"] == "2"
        t = time.time()
        code, _, body = s.form("/forms/pdfengines/split", [("a.pdf", pdf)], {"splitMode": "pages", "splitSpan": ",".join(["1-z"] * 40_000), "splitUnify": "true"})
        took = time.time() - t
        note(f"split of a 2-page PDF, splitSpan 1-z written 40,000 times: {code} in {took:.1f} s" + (f", a PDF of {pdf_info(body).get('Pages')} pages" if code == 200 else f" {short(body)}"))
        assert code == 400 and took < 10, (code, short(body), round(took, 1))
        code, _, out = s.form("/forms/pdfengines/split", [("a.pdf", pdf)], {"splitMode": "pages", "splitSpan": "1,1,z", "splitUnify": "true"})
        note(f"splitSpan 1,1,z: {code}, a PDF of {pdf_info(out).get('Pages') if code == 200 else '-'} pages")
        assert code == 200 and pdf_info(out)["Pages"] == "3", (code, short(out))

def test_an_attachment_that_unpacks_past_the_stream_limit_is_refused_with_little_memory():
    # GHSA-wgff-j5rr-qrxv: an attachment packed twice (Flate, then RunLength's 128 to 1) unpacks
    # to 600 MiB from a few kilobytes. Every filter is now held to --pdf-max-stream-bytes (litho's
    # 256 MiB unless set): 400 in litho's words, the server never holding the 600 MiB
    packed = zlib.compress(run_length_zeros(600 << 20), 9)
    pdf = pdf_carrying([("zeros.bin", packed, "[/FlateDecode /RunLengthDecode]"), ("note.txt", zlib.compress(b"a small note"), "/FlateDecode")])
    assert len(pdf) < 200_000, len(pdf)
    for flags, most in (((), 600 << 20), (("--pdf-max-stream-bytes=32MiB",), 200 << 20)):
        with Server(*flags) as s:
            s.form("/forms/pdf/extract-attachments", [("small.pdf", pdf_carrying([("note.txt", zlib.compress(b"a small note"), "/FlateDecode")]))])
            (code, _, body), peak = peak_memory(s.proc, lambda: s.form("/forms/pdf/extract-attachments", [("doc.pdf", pdf)], {"name": "zeros.bin"}))
            note(f"extract-attachments of a {len(pdf)}-byte PDF whose attachment unpacks to 600 MiB ({' '.join(flags) or 'default flags'}): {code} {short(body)}; the server's peak memory {peak / 2**20:.0f} MiB")
            assert code == 400 and b"decoded stream exceeds the stream size limit" in body, (flags, code, short(body))
            assert peak < most, (flags, f"{peak / 2**20:.0f} MiB held")
            # the small one beside it is still extracted
            code, _, body = s.form("/forms/pdf/extract-attachments", [("doc.pdf", pdf)], {"name": "note.txt"})
            note(f"the small attachment beside it: {code} {short(body)}")
            assert (code, body) == (200, b"a small note"), (code, short(body))

def test_downloads_and_archives_are_written_to_disk_as_they_come():
    # Memory held across entries: downloadFrom kept every file until all were fetched, and 9.x's
    # archives were unpacked into memory whole; both now go to the request's folder as they come,
    # so the server holds little more than one copy's buffer (each request still ends 400 here, on
    # a field, before anything reads the files)
    big = b"\0" * (120 << 20)
    with Hooks({"b1.pdf": big, "b2.pdf": big, "b3.pdf": big}) as h, Server(env={"API_ARCHIVE_MAX_RATIO": "5000"}) as s:
        fields = {"downloadFrom": json.dumps([{"url": f"http://127.0.0.1:{h.port}/static/b{i}.pdf"} for i in (1, 2, 3)]), "pdfa": "PDF/A-9z"}
        (code, _, body), peak = peak_memory(s.proc, lambda: s.form("/forms/pdfengines/merge", [], fields))
        note(f"downloadFrom of three 120 MiB files: {code} {short(body)}; files fetched {len(h.got)}; the server's peak memory {peak / 2**20:.0f} MiB")
        assert code == 400 and len(h.got) == 3, (code, short(body), len(h.got))
        assert peak < 250 << 20, f"downloads: {peak / 2**20:.0f} MiB held"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i in range(3):
                z.writestr(f"zeros{i}.pdf", b"\0" * (100 << 20))
        archive = buf.getvalue()
        (code, _, body), peak = peak_memory(s.proc, lambda: s.parts("/forms/pdf/split", [("archives", "pages.zip", archive)]))
        note(f"a {len(archive)}-byte ZIP of three 100 MiB entries under archives: {code} {short(body)}; the server's peak memory {peak / 2**20:.0f} MiB")
        assert code == 400, (code, short(body))
        assert peak < 250 << 20, f"archives: {peak / 2**20:.0f} MiB held"

def test_a_failed_webhook_request_logs_no_secret_a_field_carried():
    # GHSA-g85v-3gpx-4gw5 on the webhook path: a request that fails sends its 400 (naming the
    # value, as the caller sent it) to the error address; the log says the field and why, never the
    # value, in 8.x's words and in 9.x's
    page = [("index.html", b"<html><body><p>x</p></body></html>")]
    asks = [{"cookies": '[{"name":"a","value":"SECRETCOOKIE1"}]'}, {"extraHttpHeaders": '{"Authorization":"Bearer SECRETHEADER2","X":1}'},
            {"cookies": "SECRETNOTJSON3 [", "extraHttpHeaders": '{"Authorization":"Bearer SECRETHEADER4","X":true}'}]
    # (Gotenberg 9 tells of a failure at its events address, 8.x at its error address)
    for flags, told in (((), "Gotenberg-Webhook-Error-Url"), (("--kern-api=9",), "Gotenberg-Webhook-Events-Url")):
        with Server(*flags) as s, Hooks({}) as h:
            hook = {"Gotenberg-Webhook-Url": f"http://127.0.0.1:{h.port}/webhook", told: f"http://127.0.0.1:{h.port}/told"}
            for i, fields in enumerate(asks):
                code, _, body = s.form("/forms/chromium/convert/html", page, fields, headers=hook)
                assert code == 204, (flags, code, body)
                sent = h.wait(i + 1)
                assert sent and sent[1] == "/told" and b"SECRET" in sent[3] and b"is invalid" in sent[3], (flags, sent)
        log = s.log.read_text()
        leaked = [l for l in log.splitlines() if "SECRET" in l]
        note(f"{' '.join(flags) or 'both APIs'}: {len(asks)} failed webhook requests, each 400 sent to the {told} address naming the value; log lines with SECRET in them: {len(leaked)}")
        for line in leaked[:2]:
            note(f"  {line[:300]}")
        assert "SECRET" not in log, (flags, f"{len(leaked)} log lines with SECRET")
        assert "form field 'cookies' is invalid (" in log, (flags, log[-1500:])

def test_download_from_redirects_are_checked_at_each_hop():
    # with API_DOWNLOAD_FROM_DENY_PRIVATE_IPS, a redirect into this machine is refused at its hop
    # (127.0.0.1 counted as public here, Marqius Kern's --kern-allow-network, to stand for a site on the web)
    with Redirects() as site, Hooks({"a.pdf": b"%PDF-1.4"}) as h, Server(env={"API_DOWNLOAD_FROM_DENY_PRIVATE_IPS": "true", "KERN_ALLOW_NETWORK": "127.0.0.1/32"}) as s:
        code, _, body = s.form("/forms/pdfengines/merge", fields={"downloadFrom": f'[{{"url":"http://127.0.0.1:{site.port}/to?http://127.0.0.2:{h.port}/static/a.pdf"}}]'})
        note(f"downloadFrom redirected to http://127.0.0.2:{h.port}/static/a.pdf: {code} {short(body)}")
        assert (code, body) == (403, b"Forbidden"), (code, short(body))
        code, _, body = s.form("/forms/pdf/merge", fields={"downloadFrom": f'[{{"url":"http://127.0.0.1:{site.port}/to?http://[fec0::1]:{h.port}/static/a.pdf"}}]'})
        note(f"9.x downloadFrom redirected to http://[fec0::1]:{h.port}/static/a.pdf: {code} {short(body)}")
        assert (code, body.decode()) == (403, "Forbidden"), (code, short(body))
    log = s.log.read_text()
    assert f"'http://127.0.0.2:{h.port}/static/a.pdf' targets a non-public address" in log and f"'http://[fec0::1]:{h.port}/static/a.pdf' targets a non-public address" in log, log[-2000:]

def test_file_addresses_in_capitals_are_refused_as_in_lower_case():
    # FILE:/// is file:///: the URL route refuses it, Gotenberg's default deny-list keeps a page from
    # it, downloadFrom fetches only from the web
    with Server() as s:
        for url in ("FILE:///etc/passwd", "File:///etc/passwd", " file:///etc/passwd"):
            code, _, body = s.form("/forms/chromium/convert/url", fields={"url": url})
            note(f"URL route, url={url!r}: {code} {short(body)}")
            assert (code, body) == (400, b"file:// URLs are not accepted on this route. Use the /convert/html or /convert/markdown routes to render local HTML"), (url, code, body)
        page = f'<html><body><p>Page</p><iframe src="FILE:{ETC_PASSWD[5:]}"></iframe><img src="FILE:{ETC_PASSWD[5:]}"></body></html>'
        code, _, pdf = s.form("/forms/chromium/convert/html", [("index.html", page.encode())])
        note(f"HTML page with a frame and a picture at FILE:///etc/passwd: {code}, /etc/passwd's text in the PDF: {'root:' in pdf_text(pdf)}")
        assert code == 200 and "root:" not in pdf_text(pdf), code
        code, _, body = s.form("/forms/pdfengines/merge", fields={"downloadFrom": f'[{{"url":"FILE:{ETC_PASSWD[5:]}"}}]'})
        note(f"downloadFrom FILE:///etc/passwd: {code} {short(body)}")
        assert code in (400, 403) and b"root:" not in body, (code, short(body))
    assert f"'{ETC_PASSWD}' matches the expression from the denied list" in s.log.read_text()


# the gap each test covers (README.md), in the order they run
TESTS = [
    ("gap 1", test_special_purpose_addresses_are_refused_as_gotenberg_lists_them),
    ("gap 2", test_address_lists_match_the_address_it_leads_to),
    ("gap 3", test_a_form_of_twenty_thousand_files_of_one_name_is_answered_within_the_time_limit),
    ("gap 4", test_a_split_span_that_names_the_pages_over_and_over_is_refused_at_once),
    ("gap 5", test_an_attachment_that_unpacks_past_the_stream_limit_is_refused_with_little_memory),
    ("gap 6", test_downloads_and_archives_are_written_to_disk_as_they_come),
    ("gap 7", test_a_failed_webhook_request_logs_no_secret_a_field_carried),
    ("defended", test_download_from_redirects_are_checked_at_each_hop),
    ("defended", test_file_addresses_in_capitals_are_refused_as_in_lower_case),
]


def main():
    global BIN, CMD
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", default=str(BIN))
    a = ap.parse_args()
    BIN = Path(a.bin)
    CMD = [str(BIN)]
    os.environ.setdefault("KERN_DISABLE_FONT_DOWNLOAD", "true")
    os.environ.setdefault("KERN_DISABLE_OCR_DOWNLOAD", "true")
    version = subprocess.run([str(BIN), "--version"], capture_output=True, text=True).stdout.strip()
    print(f"{BIN}: {version}", flush=True)
    passed = failed = skipped = 0
    for which, f in TESTS:
        t = time.time()
        print(f"{which}  {f.__name__}", flush=True)
        try:
            f()
            print(f"  PASS ({time.time() - t:.1f} s)", flush=True)
            passed += 1
        except Skip as e:
            print(f"  SKIP: {e}", flush=True)
            skipped += 1
        except Exception as e:  # noqa: BLE001 - a test's failure, reported and counted
            print(f"  FAIL ({time.time() - t:.1f} s): {type(e).__name__}{e.args!r}"[:1500], flush=True)
            failed += 1
    print(f"\n{passed} passed, {failed} failed, {skipped} skipped", flush=True)
    shutil.rmtree(TMP, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
