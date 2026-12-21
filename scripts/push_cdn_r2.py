#!/usr/bin/env python3
"""Push verified AnotherEidos CDN mirror to Fan's R2 bucket sagax.

Layout: anothereidos/cdn/bundles/<file>, anothereidos/cdn/catalog_2.9.4.{bin,hash},
anothereidos/cdn/remote-bundles-manifest.json, mirror-progress.json, verify-report.json.
Resume-safe: skips objects already present with same size (lists only the
anothereidos/cdn/ prefix). Progress in cdn/push-progress.json.
Credentials are parsed from ~/workspace/your_files/sagax-r2-credentials.txt
and never printed.
"""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.config import Config as BotoConfig

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRED_FILE = os.path.expanduser("~/workspace/your_files/sagax-r2-credentials.txt")
PREFIX = "anothereidos/cdn/"


def load_creds():
    txt = open(CRED_FILE).read()

    def grab(label):
        m = re.search(label + r":\s*(\S+)", txt)
        return m.group(1) if m else None

    bucket = grab("Bucket") or "sagax"
    ak = grab("Access Key ID")
    sk = grab("Secret Access Key")
    m = re.search(r"https://[A-Za-z0-9.]+\.r2\.cloudflarestorage\.com", txt)
    assert ak and sk and m, "credentials not found"
    return bucket, ak, sk, m.group(0)


BUCKET, AK, SK, ENDPOINT = load_creds()
s3 = boto3.client(
    "s3", endpoint_url=ENDPOINT, aws_access_key_id=AK, aws_secret_access_key=SK,
    region_name="auto",
    config=BotoConfig(retries={"max_attempts": 10, "mode": "standard"},
                      connect_timeout=30, read_timeout=300, max_pool_connections=64),
)
CFG = TransferConfig(multipart_threshold=64 * 1024 * 1024,
                     multipart_chunksize=32 * 1024 * 1024, max_concurrency=8)


def existing():
    out = {}
    token = None
    while True:
        kw = {"Bucket": BUCKET, "Prefix": PREFIX, "MaxKeys": 1000}
        if token:
            kw["ContinuationToken"] = token
        r = s3.list_objects_v2(**kw)
        for o in r.get("Contents", []):
            out[o["Key"]] = o["Size"]
        if not r.get("IsTruncated"):
            break
        token = r["NextContinuationToken"]
    return out


def jobs():
    out = []
    bundles = os.path.join(BASE, "cdn", "bundles")
    for name in sorted(os.listdir(bundles)):
        out.append((os.path.join(bundles, name), PREFIX + "bundles/" + name))
    for local, key in [
        ("cdn/catalog_2.9.4.bin", PREFIX + "catalog_2.9.4.bin"),
        ("cdn/catalog_2.9.4.hash", PREFIX + "catalog_2.9.4.hash"),
        ("docs/remote-bundles-manifest.json", PREFIX + "remote-bundles-manifest.json"),
        ("cdn/mirror-progress.json", PREFIX + "mirror-progress.json"),
        ("cdn/verify-report.json", PREFIX + "verify-report.json"),
    ]:
        p = os.path.join(BASE, local)
        if os.path.exists(p):
            out.append((p, key))
    return out


def upload_one(job):
    local, key = job
    s3.upload_file(local, BUCKET, key, Config=CFG)
    return key


def main():
    all_jobs = jobs()
    have = existing()
    todo = [(l, k) for l, k in all_jobs if have.get(k) != os.path.getsize(l)]
    total_bytes = sum(os.path.getsize(l) for l, _ in all_jobs)
    todo_bytes = sum(os.path.getsize(l) for l, _ in todo)
    print(f"START jobs={len(all_jobs)} existing_prefix={len(have)} todo={len(todo)} "
          f"total_bytes={total_bytes} todo_bytes={todo_bytes}", flush=True)
    prog_path = os.path.join(BASE, "cdn", "push-progress.json")
    done = len(all_jobs) - len(todo)
    done_bytes = total_bytes - todo_bytes
    failed = []
    started = time.time()

    def save():
        tmp = prog_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"done": done, "total": len(all_jobs), "done_bytes": done_bytes,
                       "total_bytes": total_bytes, "failed": failed,
                       "started": started, "updated": time.time()}, f)
        os.replace(tmp, prog_path)

    save()
    with ThreadPoolExecutor(max_workers=32) as ex:
        futs = {ex.submit(upload_one, j): j for j in todo}
        n = 0
        for fut in as_completed(futs):
            n += 1
            local, key = futs[fut]
            try:
                fut.result()
                done += 1
                done_bytes += os.path.getsize(local)
            except Exception as e:  # noqa: BLE001
                failed.append({"key": key, "error": f"{type(e).__name__}: {e}"})
            if n % 200 == 0:
                save()
                print(f"PROGRESS done={done}/{len(all_jobs)} bytes={done_bytes}/{total_bytes} "
                      f"failed={len(failed)} elapsed={time.time()-started:.0f}s", flush=True)
    save()
    print(f"SUMMARY done={done}/{len(all_jobs)} failed={len(failed)} "
          f"elapsed={time.time()-started:.0f}s", flush=True)
    if failed:
        print("FAILED sample:", failed[:10], flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
