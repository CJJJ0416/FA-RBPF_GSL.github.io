#!/usr/bin/env python3
"""Run an isolated, loopback-only copy of the site with a writable preview API."""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from sections import upload

ROOT = Path(__file__).resolve().parents[1]
lock = threading.Lock()


def build(source, output):
    subprocess.run(
        [sys.executable, str(source / "tools/build_site.py"), "--output", str(output)],
        check=True,
        env={**os.environ, "DECAP_OAUTH_BASE_URL": ""},
    )
    path = output / "admin/catalog.json"
    catalog = json.loads(path.read_text())
    catalog["local"] = True
    path.write_text(json.dumps(catalog, ensure_ascii=False))


def copy_asset(src, dst):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def apply_change(payload):
    path = payload["path"]
    if path != "content/models/go2.json" and not re.fullmatch(
        r"content/(individual|news|research)/[a-z0-9-]+\.json", path
    ):
        raise ValueError("内容路径无效。")
    catalog = json.loads((public / "admin/catalog.json").read_text())
    current = next((e for e in [*catalog["entries"], catalog["go2"]] if e["path"] == path), None)
    if payload["sha"] != (current and current["sha"]):
        raise ValueError("原文已经更新，请刷新工作台。")
    data = payload["data"]
    if not current and not re.fullmatch(r"content/news/post-\d{8}-[a-f0-9]{12}\.json", path):
        raise ValueError("新增文章的地址无效。")
    if data is None and not (current and current["data"].get("studio")):
        raise ValueError("此条目不支持撤下。")
    with tempfile.TemporaryDirectory(dir=workspace) as temp:
        stage = Path(temp) / "source"
        shutil.copytree(source, stage, copy_function=copy_asset)
        dest = stage / path
        # Content uses copy-on-write so the previous build stays intact on error.
        dest.unlink(missing_ok=True)
        if data is not None:
            dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        for asset in payload["assets"]:
            upload(asset["id"])
            file = stage / "static/uploads" / asset["id"]
            file.parent.mkdir(exist_ok=True)
            with file.open("xb") as stream:
                stream.write(base64.b64decode(asset["content"], validate=True))
        out = Path(temp) / "public"
        build(stage, out)
        for live, new in ((source, stage), (public, out)):
            live.rename(Path(temp) / ("old-" + live.name))
            new.rename(live)


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(public), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        super().end_headers()

    def send_head(self):
        if self.headers.get("Host") != address or urlsplit(self.path).path.startswith("//"):
            self.send_error(403)
            return None
        with lock:
            return super().send_head()

    def do_POST(self):
        if (
            self.path != "/api/preview"
            or self.headers.get("Host") != address
            or self.headers.get("Origin") != "http://" + address
            or self.headers.get_content_type() != "application/json"
        ):
            self.send_error(403)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 72 * 1024 * 1024:
                raise ValueError("上传内容过大或为空。")
            payload = json.loads(self.rfile.read(size))
            with lock:
                apply_change(payload)
            status, result = 200, {"ok": True}
        except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
            status = 400
            result = {
                "error": (
                    str(error)
                    if isinstance(error, ValueError)
                    else "本机构建失败，保留了原页面。请检查内容和附件。"
                )
            }
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18262)
    args = parser.parse_args()
    address = f"127.0.0.1:{args.port}"
    with tempfile.TemporaryDirectory(prefix="rbm-preview-") as directory:
        workspace = Path(directory)
        source, public = workspace / "source", workspace / "public"
        source.mkdir()
        for item in ("admin", "content", "static", "output", "tools"):
            shutil.copytree(ROOT / item, source / item, ignore=shutil.ignore_patterns("__pycache__"))
        for item in ("index.html", "index.en.html", ".nojekyll"):
            shutil.copy2(ROOT / item, source / item)
        build(source, public)
        with ThreadingHTTPServer(("127.0.0.1", args.port), Preview) as server:
            print("http://" + address + "/admin/", flush=True)
            server.serve_forever()
