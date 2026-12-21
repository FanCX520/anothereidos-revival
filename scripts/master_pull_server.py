#!/usr/bin/env python3
"""AnotherEidos master auto-pull (runs on Fan's LA server).

Reads config.json next to this script: {"email": "...", "password": "...", "lang": "zh"}
Create it with setup_config.py (hidden password input, mode 600).
Never prints or logs the password or tokens. Writes sanitized pulls to
out/<timestamp>/, maintains out/latest, and always updates out/status.json
(last_ok preserved across failures; last_error carries only HTTP status and
the server's apierr code, never credentials).
Stdlib only.
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(BASE, "config.json")
OUT = os.path.join(BASE, "out")
STATUS = os.path.join(OUT, "status.json")
GROUPS = [100, 1001, 2001, 3001, 3101, 4001, 6001, 7001, 8001, 8101, 9001, 9101]
HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "ANADOS/5.21.0 Android OS 14 / SM-S9180",
    "X-Unity-Version": "6000.3.6f1",
}
KEEP = 14
MIN_FIELDS = 40


class PullError(Exception):
    def __init__(self, step, detail):
        super().__init__(f"{step}: {detail}")
        self.step = step
        self.detail = detail


def _apierr_of(body):
    try:
        d = json.loads(body)
    except Exception:
        return None
    if isinstance(d, dict):
        st = d.get("status")
        if isinstance(st, dict) and st.get("apierr"):
            return str(st["apierr"])[:40]
        if d.get("apierr"):
            return str(d["apierr"])[:40]
    return None


def post(step, url, payload, token=None):
    headers = dict(HEADERS)
    if token:
        headers["API-TOKEN"] = token
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
            status = r.status
    except urllib.error.HTTPError as e:
        body = e.read() if hasattr(e, "read") else b""
        apierr = _apierr_of(body)
        detail = f"http={e.code}" + (f" apierr={apierr}" if apierr else "")
        raise PullError(step, detail)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise PullError(step, f"network={type(e).__name__}")
    try:
        return status, json.loads(body)
    except Exception:
        raise PullError(step, f"http={status} non-json-response")


def strip_tokens(v):
    if isinstance(v, list):
        return [strip_tokens(x) for x in v]
    if isinstance(v, dict):
        return {k: ("" if k == "token" or k.endswith("_token") else strip_tokens(x)) for k, x in v.items()}
    return v


def find_live_token(v):
    if isinstance(v, list):
        return any(find_live_token(x) for x in v)
    if isinstance(v, dict):
        for k, x in v.items():
            if (k == "token" or k.endswith("_token")) and x:
                return True
            if find_live_token(x):
                return True
    return False


def _atomic_write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_status(state, last_error=None, extra=None):
    os.makedirs(OUT, exist_ok=True)
    old = {}
    if os.path.exists(STATUS):
        try:
            old = json.load(open(STATUS, encoding="utf-8"))
        except Exception:
            old = {}
    now = datetime.now(timezone.utc).isoformat()
    st = {
        "state": state,
        "last_attempt": now,
        "last_ok": old.get("last_ok"),
        "latest": old.get("latest"),
        "sha256": old.get("sha256"),
        "units": old.get("units"),
        "chapters": old.get("chapters"),
        "last_error": last_error,
    }
    if extra:
        st.update(extra)
    _atomic_write(STATUS, json.dumps(st, ensure_ascii=False, indent=2))
    return st


def load_config():
    if not os.path.exists(CONFIG):
        write_status("waiting_config", "config.json missing; run setup_config.py")
        print("config.json missing; run: python3 setup_config.py", flush=True)
        return None
    try:
        if os.stat(CONFIG).st_mode & 0o077:
            os.chmod(CONFIG, 0o600)
    except OSError:
        pass
    try:
        cfg = json.load(open(CONFIG, encoding="utf-8"))
    except Exception:
        write_status("waiting_config", "config.json is not valid JSON; rerun setup_config.py")
        print("config.json is not valid JSON; rerun: python3 setup_config.py", flush=True)
        return None
    email = (cfg.get("email") or "").strip()
    password = cfg.get("password") or ""
    lang = cfg.get("lang") or "zh"
    if not email or not password or password == "CHANGE_ME":
        write_status("waiting_config", "config.json not filled in yet; run setup_config.py")
        print("config.json not filled in yet; run: python3 setup_config.py", flush=True)
        return None
    return email, password, lang


def main():
    loaded = load_config()
    if loaded is None:
        return 2
    email, password, lang = loaded
    try:
        _, d1 = post("launcher_login", "https://habxbit.com/api/login", {"email": email, "password": password})
        habbit_token = d1.get("token")
        if not habbit_token:
            raise PullError("launcher_login", "no token in response")
        _, d2 = post("check_exist_user", "https://api.anothereidos-r.net/apiext/check_exist_user", {"habbit_token": habbit_token})
        uuid = (d2.get("ret") or {}).get("uuid") or ""
        _, d3 = post("game_join", "https://api.anothereidos-r.net/api/join", {"uuid": uuid, "lang": lang, "habbit_token": habbit_token})
        player = d3.get("player") or {}
        api_token = player.get("token")
        if not api_token:
            raise PullError("game_join", "no player.token in response")
        status, d4 = post("master_bundle", "https://api.anothereidos-r.net/master/bundle", {"groups": GROUPS}, token=api_token)
        if status != 200 or not isinstance(d4.get("ret"), dict):
            raise PullError("master_bundle", f"http={status} ret missing")
        ret = d4["ret"]
        if len(ret) < MIN_FIELDS:
            raise PullError("master_bundle", f"ret fields={len(ret)} below {MIN_FIELDS}")
    except PullError as e:
        write_status("error", f"{e.step}: {e.detail}")
        print(f"pull failed at {e.step}: {e.detail}", flush=True)
        return 1

    clean = strip_tokens(d4)
    if find_live_token(clean):
        write_status("error", "master_bundle: token survived sanitization; pull discarded")
        print("pull failed at master_bundle: token survived sanitization; pull discarded", flush=True)
        return 1
    text = json.dumps(clean, ensure_ascii=False, separators=(",", ":"))
    ret = clean["ret"]
    counts = {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in ret.items()}
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(OUT, stamp)
    os.makedirs(dest, exist_ok=True)
    _atomic_write(os.path.join(dest, "master-bundle.json"), text)
    manifest = {
        "pulled_at": now.isoformat(),
        "lang": lang,
        "groups": GROUPS,
        "bytes": len(text.encode()),
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "ret_field_count": len(counts),
        "counts": counts,
        "player": {"name": player.get("name"), "level": player.get("level"), "uuid": player.get("uuid")},
    }
    _atomic_write(os.path.join(dest, "master-manifest.json"), json.dumps(manifest, ensure_ascii=False, indent=2))
    latest = os.path.join(OUT, "latest")
    if os.path.islink(latest):
        os.remove(latest)
    elif os.path.exists(latest):
        shutil.rmtree(latest)
    os.symlink(stamp, latest)
    write_status("ok", None, {"last_ok": manifest["pulled_at"], "latest": stamp,
                               "sha256": manifest["sha256"], "units": counts.get("master_units"),
                               "chapters": counts.get("master_chapters")})
    pulls = sorted(d for d in os.listdir(OUT) if d and d[0].isdigit())
    for old in pulls[:-KEEP]:
        shutil.rmtree(os.path.join(OUT, old), ignore_errors=True)
    print(f"ok {stamp} units={counts.get('master_units')} chapters={counts.get('master_chapters')} bytes={manifest['bytes']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
