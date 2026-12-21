#!/usr/bin/env python3
"""Pull AnotherEidos master data with your own Habbit account (v2).

Flow (replicated from the official client, APK 5.21.0):
  1. POST https://habxbit.com/api/login          {email, password} -> token (habbit_token)
  2. POST https://api.anothereidos-r.net/api/join {uuid, lang, habbit_token} -> player.token
  3. POST https://api.anothereidos-r.net/master/bundle {groups:[...]} with API-TOKEN header

Response shape (ApiResponseMasterBase): {status, player, ret}
  - ret is ApiResponseMasterData with 40 master_* fields (39 arrays + master_game_modes object)
  - player contains the API token. This script STRIPS every token before saving,
    so master-bundle.json is safe to send onward. Never share an unsanitized capture.

Password is read with getpass (never printed, never saved).
Tokens stay in memory only: never printed, never written to disk.
Output in the current directory:
  master-bundle.json    sanitized master response (tokens removed)
  master-manifest.json  per-field counts, missing/empty fields, hashes
"""
import copy
import getpass
import hashlib
import json
import sys
import time

import requests

LAUNCHER = "https://habxbit.com/"
API = "https://api.anothereidos-r.net/"
GROUPS = [100, 1001, 2001, 3001, 3101, 4001, 6001, 7001, 8001, 8101, 9001, 9101]
LANG = "zh"

# ApiResponseMasterData fields, in client order.
EXPECTED_FIELDS = [
    "master_game_modes", "master_events", "master_event_stages", "master_exchange_items",
    "master_announcements", "master_home_banners", "master_products", "master_shops",
    "master_piece_shops", "master_product_recommends", "master_shop_recommends",
    "master_login_bonuses", "master_login_rewards_packs", "master_unit_limit_breaks",
    "master_skill_level_up", "master_skill_paramaters", "master_units", "master_unit_exps",
    "master_unit_promotions", "master_unit_arts", "master_items", "master_world_gacha_housings",
    "master_reaction", "master_still", "master_likability", "master_galleries",
    "master_equipments", "master_equipment_exps", "master_equipment_parameters",
    "master_equipment_skills", "master_equipment_skill_level_ups",
    "master_equipment_gacha_housings", "master_piece_shop_group_list", "master_battle_se",
    "master_acquisition_route", "master_story_categories", "master_stories",
    "master_story_fields", "master_chapters", "master_rewards",
]

HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    # 服务器按 UA 里的 ANADOS/版本号做版本门禁，缺了会返回 E-0001-01 + request_uninstall
    "User-Agent": "ANADOS/5.21.0 Android OS 14 / API-34 Pixel 8",
    "X-Unity-Version": "6000.3.6f1",
}


def get_uuid():
    """客户端 uuid 存本地存档固定复用；这里持久化到 ae_uuid.txt。"""
    import os
    import uuid as uuid_mod

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ae_uuid.txt")
    if os.path.exists(path):
        value = open(path, encoding="utf-8").read().strip()
        if value:
            return value
    value = str(uuid_mod.uuid4())
    with open(path, "w", encoding="utf-8") as f:
        f.write(value)
    return value


def post(url, payload, token=None):
    headers = dict(HEADERS)
    if token:
        headers["API-TOKEN"] = token
    r = requests.post(url, json=payload, headers=headers, timeout=120)
    print(f"POST {url} -> HTTP {r.status_code}, {len(r.content)} bytes")
    return r


def parse_json(r, step):
    try:
        return r.json()
    except ValueError:
        print(f"{step}: response is not JSON, first 300 chars:")
        print(r.text[:300])
        sys.exit(1)


def status_problem(data):
    """Return a human-readable problem string from ApiResponseStatus, or None."""
    st = data.get("status") if isinstance(data, dict) else None
    if not isinstance(st, dict):
        return None
    if st.get("maintenance"):
        return "server reports maintenance (status.maintenance=1); try again later"
    # 成功响应 apierr 为 "0"（字符串），error 为空；只有非零 apierr / 非空 error 才算问题
    apierr = st.get("apierr")
    if apierr not in (None, 0, "0", ""):
        return f"status.apierr = {apierr!r}"
    if st.get("error"):
        return f"status.error = {st.get('error')!r}"
    return None


def sanitize(obj):
    """Deep-copy obj with every token-like value removed."""
    obj = copy.deepcopy(obj)

    def walk(node):
        if isinstance(node, dict):
            for k in list(node.keys()):
                lk = k.lower()
                if lk == "token" or lk.endswith("_token"):
                    node[k] = ""
                else:
                    walk(node[k])
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(obj)
    return obj


def count_master_fields(ret):
    counts, missing, empty = {}, [], []
    for field in EXPECTED_FIELDS:
        if field not in ret:
            missing.append(field)
            continue
        val = ret[field]
        if isinstance(val, list):
            counts[field] = len(val)
            if not val:
                empty.append(field)
        elif isinstance(val, dict):
            counts[field] = val  # e.g. master_game_modes: {"game_mode": n}
        else:
            counts[field] = val
    extra = sorted(k for k in ret.keys() if k not in EXPECTED_FIELDS)
    return counts, missing, empty, extra


def main():
    email = input("Habbit email: ").strip()
    password = getpass.getpass("Habbit password (hidden): ")

    # 1) Launcher login -> habbit_token (top-level "token" in ApiResponseLauncherLoginBase)
    r = post(LAUNCHER + "api/login", {"email": email, "password": password})
    data = parse_json(r, "launcher login")
    habbit_token = data.get("token")
    if not habbit_token:
        print("launcher login failed.")
        print("  top-level error:", data.get("error"))
        print("  status problem:", status_problem(data))
        print("  response keys:", sorted(data.keys()))
        sys.exit(1)
    print("launcher login ok")

    # 2) User check -> existing player uuid (official flow: ConnectUserCheck before ConnectLogin)
    r = post(API + "apiext/check_exist_user", {"habbit_token": habbit_token})
    check = parse_json(r, "user check")
    exist_uuid = (check.get("ret") or {}).get("uuid")
    print(f"user check: existing uuid={'yes' if exist_uuid else 'no'}")
    join_uuid = exist_uuid or get_uuid()

    # 3) Game join -> player.token
    r = post(API + "api/join", {"uuid": join_uuid, "lang": LANG, "habbit_token": habbit_token})
    data = parse_json(r, "game join")
    player = data.get("player") or {}
    api_token = player.get("token")
    if not api_token:
        print("game join failed: no player token.")
        print("  status problem:", status_problem(data))
        print("  response keys:", sorted(data.keys()))
        print("  player keys:", sorted(player.keys()))
        print()
        print("If this account has never entered the game, the server may need a")
        print("character first: open the official client once, create your character,")
        print("then run this script again. This script never creates a character.")
        # Redacted debug info only (no tokens).
        debug = {
            "step": "api/join",
            "keys": sorted(data.keys()),
            "status": {k: (data.get("status") or {}).get(k) for k in ("status", "error", "apierr", "maintenance")},
            "player_keys": sorted(player.keys()),
            "player_name": player.get("name"),
            "player_level": player.get("level"),
        }
        with open("join-debug.json", "w", encoding="utf-8") as f:
            json.dump(debug, f, ensure_ascii=False, indent=2)
        print("redacted debug written to join-debug.json (safe to send)")
        sys.exit(1)
    print(f"join ok: player name={player.get('name')!r} level={player.get('level')}")

    # 4) Master bundle
    r = post(API + "master/bundle", {"groups": GROUPS}, token=api_token)
    data = parse_json(r, "master bundle")
    problem = status_problem(data)
    ret = data.get("ret")
    if r.status_code != 200 or problem or not isinstance(ret, dict):
        print("master pull failed.")
        print("  HTTP:", r.status_code)
        print("  status problem:", problem)
        print("  ret type:", type(ret).__name__)
        sys.exit(1)

    counts, missing, empty, extra = count_master_fields(ret)
    if "master_units" in missing or "master_chapters" in missing:
        print("master pull looks incomplete: core fields missing:", missing)
        sys.exit(1)

    clean = sanitize(data)
    body = json.dumps(clean, ensure_ascii=False).encode("utf-8")
    with open("master-bundle.json", "wb") as f:
        f.write(body)

    manifest = {
        "pulled_at_unix": int(time.time()),
        "lang": LANG,
        "groups": GROUPS,
        "player_name": player.get("name"),
        "player_level": player.get("level"),
        "sanitized": True,
        "note": "player.token and every *_token value were stripped before saving",
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "md5": hashlib.md5(body).hexdigest(),
        "field_counts": counts,
        "missing_fields": missing,
        "empty_fields": empty,
        "extra_fields": extra,
        "expected_field_total": len(EXPECTED_FIELDS),
        "present_field_total": len(EXPECTED_FIELDS) - len(missing),
    }
    with open("master-manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("saved master-bundle.json (sanitized) and master-manifest.json")
    print(f"fields present: {manifest['present_field_total']}/{len(EXPECTED_FIELDS)}")
    if missing:
        print("missing fields:", missing)
    if empty:
        print("empty fields:", empty)
    for field in EXPECTED_FIELDS:
        if field in counts:
            print(f"  {field}: {counts[field]}")
    print("send master-bundle.json + master-manifest.json onward; do not send any raw capture")


if __name__ == "__main__":
    main()
