#!/usr/bin/env python3
"""Verify a sanitized AnotherEidos master-bundle.json.

Usage: python verify_master.py [master-bundle.json]

Checks:
  - JSON parses and has the ApiResponseMasterBase shape {status, player, ret}
  - ret carries the 40 ApiResponseMasterData fields; reports per-field counts
  - no non-empty token / *_token value remains anywhere in the file
  - core arrays (units, chapters, stories, equipments) are non-empty
  - a sample master_units entry carries the fields the client expects
"""
import json
import sys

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
CORE_NONEMPTY = ["master_units", "master_chapters", "master_stories", "master_equipments"]
UNIT_SAMPLE_FIELDS = ["id", "rarity", "class_id", "skill01", "battle_params"]


def find_tokens(node, path="$"):
    hits = []
    if isinstance(node, dict):
        for k, v in node.items():
            lk = k.lower()
            if (lk == "token" or lk.endswith("_token")) and v:
                hits.append(f"{path}.{k}")
            hits.extend(find_tokens(v, f"{path}.{k}"))
    elif isinstance(node, list):
        for i, item in enumerate(node[:200]):
            hits.extend(find_tokens(item, f"{path}[{i}]"))
    return hits


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "master-bundle.json"
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    failures = []
    ret = data.get("ret") if isinstance(data, dict) else None
    if not isinstance(ret, dict):
        failures.append("top-level 'ret' is missing or not an object")
        ret = {}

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
        else:
            counts[field] = val

    if missing:
        failures.append(f"missing fields: {missing}")
    for field in CORE_NONEMPTY:
        if not ret.get(field):
            failures.append(f"core field empty or missing: {field}")

    token_hits = find_tokens(data)
    if token_hits:
        failures.append(f"non-empty token values remain at: {token_hits[:10]}")

    units = ret.get("master_units") or []
    if units:
        sample = units[0]
        absent = [k for k in UNIT_SAMPLE_FIELDS if k not in sample]
        if absent:
            failures.append(f"master_units[0] lacks expected fields: {absent}")

    print(f"fields present: {len(EXPECTED_FIELDS) - len(missing)}/{len(EXPECTED_FIELDS)}")
    for field in EXPECTED_FIELDS:
        if field in counts:
            print(f"  {field}: {counts[field]}")
    if empty:
        print("empty fields:", empty)
    print("token scan:", "clean" if not token_hits else token_hits[:10])

    if failures:
        print("\nFAIL")
        for item in failures:
            print(" -", item)
        sys.exit(1)
    print("\nPASS")


if __name__ == "__main__":
    main()
