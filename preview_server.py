#!/usr/bin/env python3
"""Small local portfolio server with automatic browser refresh on file changes."""

import hashlib
import json
import mimetypes
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
STATUS_PATH = "/__preview_status"


def content_version():
    digest = hashlib.blake2b(digest_size=12)
    for folder, directories, filenames in os.walk(ROOT):
        directories[:] = [name for name in directories if name not in {".git", "__pycache__"}]
        for filename in sorted(filenames):
            if filename == ".DS_Store":
                continue
            path = Path(folder) / filename
            try:
                stat = path.stat()
            except OSError:
                continue
            relative = path.relative_to(ROOT).as_posix()
            digest.update(f"{relative}:{stat.st_mtime_ns}:{stat.st_size}\n".encode())
    return digest.hexdigest()


class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        request_path = urlsplit(self.path).path
        if request_path == STATUS_PATH:
            body = content_version().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        file_path = Path(self.translate_path(request_path))
        if file_path.is_dir():
            file_path = file_path / "index.html"

        if file_path.is_file() and file_path.suffix.lower() in {".html", ".htm"}:
            self._serve_html(file_path)
            return

        super().do_GET()

    def _serve_html(self, path):
        body = path.read_bytes()
        version = json.dumps(content_version())
        refresh = f"""
<script>
(() => {{
  let version = {version};
  const checkForChanges = async () => {{
    try {{
      const response = await fetch("{STATUS_PATH}", {{ cache: "no-store" }});
      const currentVersion = await response.text();
      if (currentVersion !== version) {{
        window.location.reload();
        return;
      }}
    }} catch (_) {{}}
    window.setTimeout(checkForChanges, 1000);
  }};
  window.setTimeout(checkForChanges, 1000);
}})();
</script>
""".encode()
        closing_body = body.lower().rfind(b"</body>")
        if closing_body >= 0:
            body = body[:closing_body] + refresh + body[closing_body:]
        else:
            body += refresh

        content_type = mimetypes.guess_type(path.name)[0] or "text/html"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), PreviewHandler)
    print(f"Serving {ROOT} at http://127.0.0.1:{port}/")
    print("Save a file to refresh the browser. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPreview server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
