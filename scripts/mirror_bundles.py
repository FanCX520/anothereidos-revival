#!/usr/bin/env python3
"""Mirror AnotherEidos Addressables bundles from CDN with resume + size verification.

Reads docs/remote-bundles-manifest.json (list of {name/url/size...}), downloads to
cdn/bundles/ with the exact Unity UA the CDN requires. Skips files already present
with matching size. Writes progress to cdn/mirror-progress.json.
"""
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(BASE, "docs", "remote-bundles-manifest.json")
OUTDIR = os.path.join(BASE, "cdn", "bundles")
PROGRESS = os.path.join(BASE, "cdn", "mirror-progress.json")
HEADERS = {
    "User-Agent": "UnityPlayer/6000.3.6f1 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
    "X-Unity-Version": "6000.3.6f1",
    "Accept-Encoding": "identity",
}
WORKERS = 8
lock = threading.Lock()
state = {"done": 0, "bytes": 0, "failed": [], "started": time.time(), "total": 0, "total_bytes": 0}


def entry_url(e):
    for k in ("url", "download_url", "remote_url"):
        if e.get(k):
            return e[k]
    name = e.get("name") or e.get("bundle") or e.get("file")
    return f"https://api-cf.anothereidos-r.net/download/addressable/au/Android/{name}"


def entry_name(e):
    return e.get("name") or e.get("bundle") or e.get("file") or entry_url(e).rsplit("/", 1)[-1]


def save_progress():
    tmp = PROGRESS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PROGRESS)


def fetch(e):
    name = entry_name(e)
    size = e.get("size") or e.get("bytes") or e.get("file_size")
    path = os.path.join(OUTDIR, name)
    if size and os.path.exists(path) and os.path.getsize(path) == size:
        return ("skip", name, size)
    url = entry_url(e)
    part = path + ".part"
    for attempt in range(4):
        try:
            with requests.get(url, headers=HEADERS, stream=True, timeout=120) as r:
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}")
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            got = os.path.getsize(part)
            if size and got != size:
                raise RuntimeError(f"size {got} != {size}")
            os.replace(part, path)
            return ("ok", name, got)
        except Exception as ex:  # noqa: BLE001
            if attempt == 3:
                return ("fail", name, str(ex))
            time.sleep(2 * (attempt + 1))
    return ("fail", name, "unreachable")


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    entries = json.load(open(MANIFEST, encoding="utf-8"))
    state["total"] = len(entries)
    state["total_bytes"] = sum((e.get("size") or e.get("bytes") or e.get("file_size") or 0) for e in entries)
    print(f"mirror start: {state['total']} bundles, {state['total_bytes']} bytes", flush=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = {pool.submit(fetch, e): e for e in entries}
        for fut in as_completed(futs):
            status, name, info = fut.result()
            with lock:
                if status in ("ok", "skip"):
                    state["done"] += 1
                    state["bytes"] += info or 0
                else:
                    state["failed"].append({"name": name, "error": info})
                if state["done"] % 100 == 0 or status == "fail":
                    save_progress()
                    print(f"{state['done']}/{state['total']} done, failed={len(state['failed'])} last={name}", flush=True)
    save_progress()
    print(f"mirror finished: done={state['done']} failed={len(state['failed'])}", flush=True)
    return 1 if state["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
