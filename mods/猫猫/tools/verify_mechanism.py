"""Check the amulet-to-skill relationship against this Mod's extracted assets."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
MEDITATION = ROOT.parent / "冥想功能"
sys.path.insert(0, str(MEDITATION / "research/third_party/master-looter/scripts"))
from cdtables import load_table, parse_item  # noqa: E402


def main():
    assets = ROOT / "research/assets/0008/gamedata/binarystaticinfo__/bin"
    items = [(key, record) for key, record in load_table("iteminfo", assets)
             if b"Pet_Bond_Amulet" in record]
    if len(items) != 1:
        raise ValueError(f"Expected one matching item, found {len(items)}")
    item_key, item_raw = items[0]
    item, _ = parse_item(item_raw)
    if item_key != 1003929 or item["key"] != item_key or item["string_key"] != "Pet_Bond_Amulet":
        raise ValueError("Unexpected charm identity")
    if item["_end"] != item["_len"] or item["equip_passive_skill_list"] != [{"skill": 9136, "level": 1}]:
        raise ValueError("Charm parser boundary or passive skill mismatch")

    skills = [(key, record) for key, record in load_table("skill", assets) if key == 9136]
    if len(skills) != 1 or b"Equip_Passive_KeepDocking" not in skills[0][1]:
        raise ValueError("Passive skill is missing or changed")
    result = {"game_build": "1.0.0.2850", "status": "static_relation_only",
              "item_key": item_key, "item_name": item["string_key"], "passive_skill_key": 9136,
              "passive_skill_name": "Equip_Passive_KeepDocking", "passive_skill_level": 1,
              "item_row_sha256": hashlib.sha256(item_raw).hexdigest(),
              "skill_row_sha256": hashlib.sha256(skills[0][1]).hexdigest(),
              "does_not_prove": ["runtime application path", "independent toggle", "cat selection"]}
    output = ROOT / "research/MECHANISM.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Verified item {item_key} grants passive skill 9136; runtime behavior remains unverified")


if __name__ == "__main__":
    main()
