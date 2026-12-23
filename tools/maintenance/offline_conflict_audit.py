"""Read-only audit of current release ZIPs and their documented game patch sites."""

from collections import defaultdict
from pathlib import Path
import hashlib
import json
import zipfile

import pefile


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "offline-conflicts-2026-09-15"
GAME = Path("E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe")
SITES = {
    "马上武器安放": [0xa55e61, 0xa55fce, 0x650b68, 0x6513e6],
    "比吉奥内模型替换": [0x2bb7810, 0x4062c0, 0x2baf400, 0x2bb04a0, 0x651420, 0x10438600],
    "滑翔弓模型闪现修复": [0xa55e89, 0xa55fa5],
    "火枪免装弹": [0x2d9b650],
    "技能升级解限和派遣任务要求解除": [0x208b070, 0x2b27e90, 0xa55ebc],
    "猫猫": [0x33fcae0],
    "冥想功能": [0x33fc870, 0x11278e0, 0x8dec750, 0x1f9f520, 0x8de00a0, 0x875d260,
             0x2cc8fc0, 0x3cd4190, 0xc532d0, 0xc56ed0, 0x3cd37e0, 0x48e0a0,
             0x3a62231, 0x3cdec42, 0x3b773cd, 0x452faa, 0x2800230, 0x2a2c7e0, 0x26e2930,
             0x282a470, 0x2887030, 0x26b29d0],
    "取消收武器警惕状态": [0x2374389],
    "提灯按需显示": [0xa55e9a, 0xa55edc],
    "无限生存与风雨项链零冷却": [0xc45bacb, 0x1719490, 0x171f963, 0x1719495,
                         0x1704a95, 0x23500e0, 0x23501b0, 0x171f810],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mods = {}
    paths = defaultdict(list)
    for mod in sorted(SITES):
        packages = list((ROOT / "mods" / mod / "dist").glob("*.zip"))
        assert len(packages) == 1, (mod, packages)
        path = packages[0]
        check = path.with_suffix(path.suffix + ".sha256")
        expected = check.read_text("utf-8-sig").split()[0].lower()
        actual = sha(path.read_bytes())
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            names = [n for n in z.namelist() if not n.endswith("/")]
            asi = [n for n in names if n.lower().endswith(".asi")]
            ini = [n for n in names if n.lower().endswith(".ini")]
            assert len(asi) == 1, (mod, asi)
            binary = z.read(asi[0])
            module = pefile.PE(data=binary)
            imports = {item.name for dll in module.DIRECTORY_ENTRY_IMPORT for item in dll.imports}
            patch_coordinator = "REDMOD.PatchCoordinator.v1".encode("utf-16le") in binary
            patch_coordinator &= {b"CreateMutexW", b"WaitForSingleObject", b"ReleaseMutex"} <= imports
            for n in names:
                # Each DMM package has its own manifest; it is metadata, not
                # a mounted game resource shared by different mods.
                if n.startswith("Resources/files/"):
                    paths[n.lower()].append((mod, sha(z.read(n))))
            mods[mod] = {"package": str(path.relative_to(ROOT)), "sha256": actual,
                         "sha256_matches": actual == expected, "zip_crc_ok": bad is None,
                         "entry_count": len(names), "asi": asi, "ini": ini,
                         "ini_names_match_asi": all(n[:-4] in [a[:-4] for a in asi] for n in ini),
                         "process_patch_coordinator_present": patch_coordinator}
    pe = pefile.PE(str(GAME), fast_load=True)
    vtable_slot = int.from_bytes(pe.get_data(0x5a49f08, 8), "little")
    vtable_query = int.from_bytes(pe.get_data(0x5a49f28, 8), "little")
    assert vtable_slot == pe.OPTIONAL_HEADER.ImageBase + 0x2d9b650
    assert vtable_query == pe.OPTIONAL_HEADER.ImageBase + 0x2d9ad90
    rows = []
    for mod, sites in SITES.items():
        for rva in sites:
            # x86-64 instructions are at most 15 bytes. A conservative 16-byte
            # range therefore covers any first-instruction boundary and the
            # common 5/14-byte detour encodings without an external decoder.
            size = 16
            rows.append({"mod": mod, "rva": hex(rva), "audit_bytes": size,
                         "end_exclusive": hex(rva + size)})
    overlaps = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a["mod"] == b["mod"]:
                continue
            ax, bx = int(a["rva"], 16), int(b["rva"], 16)
            if ax < int(b["end_exclusive"], 16) and bx < int(a["end_exclusive"], 16):
                overlaps.append([a["mod"], a["rva"], b["mod"], b["rva"]])
    collisions = {n: owners for n, owners in paths.items() if len(owners) > 1}
    report = {"scope": f"{len(mods)} current dist packages; static 2850 EXE; no game process or game file writes",
              "game_exe": str(GAME), "packages": mods, "hook_sites": rows,
              "patch_overlaps": overlaps, "resource_path_collisions": collisions,
              "pointer_slots": [{"mod": "冥想功能", "rva": "0x5a49f08", "size": 8,
                                 "original_target_rva": "0x2d9b650", "kind": "clock vtable dispatch"}],
              "data_slot_note": "Meditation also patches three input import pointers at 0x50de6a8/0x50de728/0x50de930; no other current project source was found patching these slots.",
              "limits": "Minimum five-byte instruction spans, not every possible SafetyHook extension; load order and third-party modules require separate runtime verification."}
    (OUT / "AUDIT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"packages": len(mods), "all_sha_crc_ini_ok": all(v["sha256_matches"] and v["zip_crc_ok"] and v["ini_names_match_asi"] for v in mods.values()),
                      "all_process_patch_coordinators_present": all(v["process_patch_coordinator_present"] for v in mods.values()),
                      "hook_sites": len(rows), "overlaps": overlaps, "resource_collisions": collisions}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
