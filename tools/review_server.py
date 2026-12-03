#!/usr/bin/env python3
"""Local review board for paid generations: the "approve before you generate" loop.

The agent writes a queue of cards (one card = one planned generation) into a JSON file.
The human opens the board in a browser and, for every card, sees:
  1. the exact reference files that will be uploaded (and can remove some or drop in new ones),
  2. the exact prompt, model, settings and estimated cost (and can edit the prompt in place),
  3. after the run, every result next to the request, with a verdict: keep / revise / drop.
The agent generates only cards marked "generate", and acts only on recorded verdicts.

Standard library only. Serves files only from inside --root, binds to 127.0.0.1 by default.
Every save of the queue keeps a timestamped backup next to it.

Routes:
  GET  /                 the board page (review_board/index.html next to this script, or --page)
  GET  /api/queue        the queue JSON (an empty queue if the file does not exist yet)
  POST /api/queue        save the queue (backup first)
  GET  /file?p=<rel>     a file inside --root (Range requests supported, for video seeking)
  POST /api/upload?item=<id>&name=<file>   store a dropped file in <queue dir>/inbox/<id>/
"""
import argparse
import json
import mimetypes
import re
import shutil
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

HERE = Path(__file__).resolve().parent
EMPTY_QUEUE = {"title": "Review board", "budget": {"unit": "credits", "spent": 0, "total": 0},
               "candidates": {}, "items": []}


def make_handler(root: Path, queue: Path, page: Path):
    board_dir = queue.parent

    def safe(rel: str) -> Path:
        """Resolve a relative path and refuse anything outside the project root."""
        p = (root / unquote(rel).replace("\\", "/").lstrip("/")).resolve()
        if p != root and root not in p.parents:
            raise PermissionError(rel)
        return p

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            sys.stderr.write("%s %s\n" % (self.command, self.path[:120]))

        def send(self, code, body=b"", ctype="application/json; charset=utf-8", extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html"):
                if not page.is_file():
                    return self.send(500, b'{"error":"board page not found"}')
                return self.send(200, page.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/queue":
                body = queue.read_bytes() if queue.is_file() else json.dumps(EMPTY_QUEUE).encode()
                return self.send(200, body)
            if u.path == "/file":
                try:
                    p = safe(parse_qs(u.query).get("p", [""])[0])
                except PermissionError:
                    return self.send(403, b'{"error":"outside project root"}')
                if not p.is_file():
                    return self.send(404, b'{"error":"not found"}')
                return self.serve_file(p)
            return self.send(404, b'{"error":"no route"}')

        do_HEAD = do_GET

        def serve_file(self, p: Path):
            size = p.stat().st_size
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            rng = self.headers.get("Range")
            m = re.match(r"bytes=(\d*)-(\d*)", rng) if rng else None
            if m and size:
                start = int(m[1]) if m[1] else 0
                end = min(int(m[2]) if m[2] else size - 1, size - 1)
                if start > end:
                    return self.send(416, b"", ctype, {"Content-Range": f"bytes */{size}"})
                with open(p, "rb") as f:
                    f.seek(start)
                    body = f.read(end - start + 1)
                return self.send(206, body, ctype,
                                 {"Content-Range": f"bytes {start}-{end}/{size}", "Accept-Ranges": "bytes"})
            return self.send(200, p.read_bytes(), ctype, {"Accept-Ranges": "bytes"})

        def do_POST(self):
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if u.path == "/api/queue":
                try:
                    data = json.loads(body.decode("utf-8"))
                except ValueError:
                    return self.send(400, b'{"error":"invalid JSON"}')
                data["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
                if queue.is_file():
                    backup = board_dir / "backup"
                    backup.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(queue, backup / f"{queue.stem}_{time.strftime('%Y%m%d_%H%M%S')}.json")
                queue.parent.mkdir(parents=True, exist_ok=True)
                queue.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
                return self.send(200, json.dumps({"ok": True, "updated": data["updated"]}).encode())
            if u.path == "/api/upload":
                q = parse_qs(u.query)
                item = re.sub(r"[^\w\-]", "_", q.get("item", ["misc"])[0]) or "misc"
                name = re.sub(r"[^\w\-. ()]", "_", Path(unquote(q.get("name", ["file"])[0])).name) or "file"
                target = board_dir / "inbox" / item
                target.mkdir(parents=True, exist_ok=True)
                (target / name).write_bytes(body)
                rel = (target / name).resolve().relative_to(root).as_posix()
                return self.send(200, json.dumps({"ok": True, "path": rel}, ensure_ascii=False).encode())
            return self.send(404, b'{"error":"no route"}')

    return Handler


def main():
    ap = argparse.ArgumentParser(
        description="Serve a local review board for approving paid generations before they run.",
        epilog="Example: python tools/review_server.py --root . --queue review/queue.json --port 8765")
    ap.add_argument("--root", default=".", help="project root; only files inside it are served (default: cwd)")
    ap.add_argument("--queue", default="review/queue.json",
                    help="queue JSON, relative to --root (default: review/queue.json); backups and the "
                         "upload inbox go next to it")
    ap.add_argument("--page", default=str(HERE / "review_board" / "index.html"),
                    help="board HTML page (default: review_board/index.html next to this script)")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default: 127.0.0.1, local only)")
    ap.add_argument("--port", type=int, default=8765, help="port (default: 8765)")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    queue = (root / a.queue).resolve()
    if root not in queue.parents:
        sys.exit("--queue must be inside --root")
    page = Path(a.page).resolve()
    server = ThreadingHTTPServer((a.host, a.port), make_handler(root, queue, page))
    print(f"Review board: http://{a.host}:{a.port}  (queue: {queue.relative_to(root).as_posix()})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
