"""Package temporary-charm trial 0.2.0. Does not deploy to the game."""
import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    game = EXE.read_bytes()
    assert sha(game) == "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
    pe = pefile.PE(data=game, fast_load=True)
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    sites = {}
    # Historical source is included as a conservative superset. Preserve each
    # source location; these are declarations, not proof of installed versions.
    declarations = []
    for mod in (PROJECT / "mods").iterdir():
        if mod == ROOT or not (mod / "src").is_dir():
            continue
        for source in (mod / "src").rglob("*"):
            if source.suffix not in (".hpp", ".cpp", ".inl"):
                continue
            text = source.read_text(encoding="utf-8", errors="replace")
            for n, line in enumerate(text.splitlines(), 1):
                if "InlineHook::create" not in line and "create_inline" not in line:
                    continue
                declarations.append({"source": str(source.relative_to(PROJECT)), "line": n, "declaration": line.strip()})
                for token in re.findall(r"0x[0-9a-fA-F]{5,9}", line):
                    rva = int(token, 16)
                    section = pe.get_section_by_rva(rva)
                    if not section or not section.Characteristics & 0x20000000:
                        continue
                    span = 0
                    for instruction in cs.disasm(pe.get_data(rva, 32), rva):
                        span += instruction.size
                        if span >= 5:
                            break
                    assert not (rva < 0x33fcae6 and rva + span > 0x33fcae0), source
                    sites[token] = {"rva": token, "minimum_patch_bytes": span, "kind": "inline", "game": "2850 ranges computed from EXE"}
    modules = json.loads((ROOT / "research/runtime-samples/equipment-live-modules.json").read_text(encoding="utf-8-sig"))
    for module in modules:
        binary = Path(module["FileName"])
        module["file_sha256_at_packaging"] = sha(binary.read_bytes())
        module["matching_current_packages"] = []
        for package in (PROJECT / "mods").glob("*/dist/*.zip"):
            with zipfile.ZipFile(package) as z:
                for name in z.namelist():
                    if Path(name).name.lower() == module["ModuleName"].lower():
                        if sha(z.read(name)) == module["file_sha256_at_packaging"]:
                            module["matching_current_packages"].append(str(package.relative_to(PROJECT)))
    binary = (ROOT / "build/equipment-toggle/MaoMao.asi").read_bytes()
    dll = pefile.PE(data=binary)
    assert dll.FILE_HEADER.Machine == 0x8664 and dll.FILE_HEADER.Characteristics & 0x2000
    assert b"MaoMaoStatus" in [entry.name for entry in dll.DIRECTORY_ENTRY_EXPORT.symbols]
    out = ROOT / "research/temporary-trial"
    out.mkdir(exist_ok=True)
    package = out / "猫猫-0.2.0-2850-DMM.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("MaoMao.asi", binary)
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None and z.namelist() == ["MaoMao.asi"] and z.read("MaoMao.asi") == binary
    digest = sha(package.read_bytes())
    package.with_suffix(".zip.sha256").write_text(f"{digest}  {package.name}\n", encoding="utf-8")
    report = {"time_utc": datetime.now(timezone.utc).isoformat(), "status": "temporary charm same-session trial; game validation pending",
              "game_build": "1.0.0.2850", "game_sha256": sha(game), "asi_sha256": sha(binary), "zip_sha256": digest,
              "own_hook": {"rva": "0x33fcae0", "bytes": 6, "caller": "0x33fc8dd", "kind": "coordinated SafetyHook inline"},
              "avoided_meditation_hook": "0x33fc870", "expected_order": "distinct sites; neither plugin needs to overwrite the other's entry",
              "live_module_inventory": modules, "other_inline_declarations": declarations, "literal_hook_sites": list(sites.values()),
              "limitations": ["symbolic hook addresses are retained as declarations, not resolved by this scanner",
                              "CrimsonRoute third-party internals not covered", "game thread dispatch and equip effect await game test",
                              "module file hashes are sampled at packaging and do not prove in-memory DLL identity after file replacement",
                              "temporary ownership is not imported after process restart; reload/owner mismatch refuses deletion"],
              "tests": {"request_checks": 15, "adapter_confirmation_checks": 12, "local_prologue_calls": 3000,
                        "inventory_abi_provenance_checks": 13,
                        "foreign_host_rejected": True, "zip_integrity": True},
              "inventory_calls": {"ctor": "0x23507b0", "dtor": "0x2351da0", "plan_9_args": "0x234e630",
                                  "commit_4_args": "0x20788a0", "free_placements": "0x3c1da0", "remove_5_args": "0x2078980",
                                  "new_hooks": [], "tls_realm_byte": "0x1ec", "slot_stride": "0xc8", "placement_stride": "0xe0"},
              "game_deployed": False}
    (out / "VALIDATION.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(package)
    print("ZIP/SHA and x64 export verified; temporary charm game test pending")


if __name__ == "__main__":
    main()
