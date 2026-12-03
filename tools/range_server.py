#!/usr/bin/env python3
"""Static file server with HTTP Range support, for browser animatics, cut previews and review pages.

Python's built-in `python -m http.server` answers every request with the whole file (200 OK), so an
HTML <video> cannot seek: setting currentTime jumps back to 0, and scrubbing a timeline is impossible.
This server answers "Range: bytes=a-b" (and the suffix form "bytes=-N") with 206 Partial Content,
and 416 with "Content-Range: bytes */size" for a range past the end.
It also sends Cache-Control: no-cache, so a re-rendered clip with the same name is not served stale.

Binds to 127.0.0.1 by default: keep it local. Browsers abort and re-open connections constantly while
seeking; those disconnects are expected and are not printed as errors.
Standard library only.
"""
import argparse
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RANGE = re.compile(r"bytes=(\d*)-(\d*)$")


class RangeHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        self._left = None
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        m = RANGE.match(rng.strip())
        if not m or (not m.group(1) and not m.group(2)):
            return super().send_head()  # unsupported or multi-range form: send the whole file
        size = os.path.getsize(path)
        a, b = m.group(1), m.group(2)
        if a:
            start = int(a)
            end = min(int(b), size - 1) if b else size - 1
        else:  # suffix range: the last N bytes
            start = max(0, size - int(b))
            end = size - 1
        if start >= size or start > end:
            self.send_response(416, "Requested Range Not Satisfiable")
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._left = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, "_left", None)
        try:
            if left is None:
                return super().copyfile(source, outputfile)
            while left > 0:
                chunk = source.read(min(65536, left))
                if not chunk:
                    break
                outputfile.write(chunk)
                left -= len(chunk)
        except ConnectionError:  # reset/aborted/broken pipe: the browser moved on (seek, tab closed)
            pass
        finally:
            self._left = None

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser(
        description="Serve a folder over HTTP with Range support so <video> elements can seek.",
        epilog="Examples\n"
               "  python tools/range_server.py --root edit --port 8770\n"
               "  python tools/range_server.py --root . --port 8771   # then open http://127.0.0.1:8771/edit/animatic.html",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="folder to serve (default: current folder)")
    ap.add_argument("--port", type=int, default=8770, help="port (default: 8770)")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1; keep it local)")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    srv = ThreadingHTTPServer((a.host, a.port), partial(RangeHandler, directory=root))
    print(f"serving {root} on http://{a.host}:{a.port} (Range supported); Ctrl+C to stop", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
