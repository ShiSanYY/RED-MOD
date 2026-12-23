"""Build a pinned 8.1.2-derived XunLu prototype without touching the game.

The supplied original's frame renderer stays intact. This remains a binary
derivative and must pass native and in-game verification before delivery.
"""

from pathlib import Path
import configparser
import hashlib
import json
import os
import struct
import subprocess

import pefile

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
BUILD = MOD / "build/reuse-8.1.2"
SOURCE = MOD / "research/original-8.1.2/CrimsonRoute.asi"
ORIGINAL_HASH = "4502838be362537d37e0b6b6991dad636d221204dd76290eab373e6810a9b7ce"
GAME = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
GAME_HASH = "57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7"
ZIG = ROOT / "mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def align(number, amount):
    return (number + amount - 1) // amount * amount


def restricted_ini(pe):
    start = 0x478DC0
    original = pe.get_string_at_rva(start)
    assert original.startswith(b"; CrimsonRoute") and b"Renderer=Present" in original
    body = original.decode("utf-8").replace("\r\r\n", "\n").replace("\r\n", "\n")
    lines = []
    section = ""
    overrides = {
        ("SettingsWindow", "ManageLocationsHotkey"): "",
        ("SettingsWindow", "ShowNavigationHint"): "0",
        ("WorldRoute", "Enabled"): "0",
        ("Controls", "ToggleHotkey"): "",
        ("TravelHistory", "Enabled"): "0",
        ("MapMarkers", "Enabled"): "0",
        ("LocationsData", "Enabled"): "0",
        ("Locations", "Enabled"): "0",
        ("Routing", "CalculateAlternativeRoutes"): "0",
        ("Routing", "ManualRouteModifier"): "",
        ("Navigation", "Enabled"): "0",
        ("RouteInformation", "Enabled"): "0",
        ("AutoMove", "Enabled"): "0",
        ("API", "Enabled"): "0",
    }
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(";"):
            continue
        if stripped.startswith("["):
            section = stripped[1:stripped.index("]")]
            lines.append(stripped)
            continue
        key, sep, value = stripped.partition("=")
        assert sep, (section, stripped)
        value = overrides.get((section, key), value)
        if section == "FeatureTour":
            value = "1"
        lines.append(f"{key}={value}")
    ini = ("; XunLu 0.2.2 / derived from authorized CrimsonRoute 8.1.2\r\n"
           "; Map routes only: no movement, hotkeys, 3D trail or extra UI.\r\n"
           + "\r\n".join(lines) + "\r\n").encode("utf-8")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(ini.decode("utf-8"))
    assert parser["Rendering"]["Renderer"] == "Present"
    assert parser["Routing"]["AutomaticRouting"] == "1"
    assert parser["AutoMove"]["Enabled"] == "0"
    assert len(ini) + 3 <= len(original)
    embedded = ini + b";" + b" " * (len(original) - len(ini) - 3) + b"\r\n"
    assert len(embedded) == len(original)
    return start, original, embedded, ini


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    raw = SOURCE.read_bytes()
    assert sha(raw) == ORIGINAL_HASH
    assert sha(GAME.read_bytes()) == GAME_HASH
    pe = pefile.PE(data=raw)
    environment = os.environ | {
        "ZIG_GLOBAL_CACHE_DIR": str(MOD / "build/zig-global"),
        "ZIG_LOCAL_CACHE_DIR": str(MOD / "build/zig-local"),
    }
    helper = BUILD / "connector_812.dll"
    subprocess.run([
        str(ZIG), "c++", str(MOD / "src/connector_812.cpp"),
        "-o", str(helper), "-target", "x86_64-windows-gnu", "-shared",
        "-nostdlib", "-ffreestanding", "-fno-exceptions", "-fno-rtti",
        "-fno-stack-protector", "-fno-builtin", "-fno-math-errno",
        "-fms-extensions", "-O2", "-Wl,--entry,xunlu_entry",
    ], env=environment, check=True)
    ext = pefile.PE(str(helper))
    assert not hasattr(ext, "DIRECTORY_ENTRY_IMPORT")
    assert not hasattr(ext, "DIRECTORY_ENTRY_BASERELOC")
    assert not ext.OPTIONAL_HEADER.DATA_DIRECTORY[9].VirtualAddress
    delta = align(pe.OPTIONAL_HEADER.SizeOfImage, 4096)
    exports = {symbol.name.decode(): delta + symbol.address
               for symbol in ext.DIRECTORY_ENTRY_EXPORT.symbols}
    data = next(s for s in ext.sections if s.Name.rstrip(b"\0") == b".data")
    pdata = next(s for s in ext.sections if s.Name.rstrip(b"\0") == b".pdata")
    data_rva, table_rva = data.VirtualAddress, pdata.VirtualAddress
    assert data_rva < table_rva and align(data.Misc_VirtualSize, 4096) <= table_rva - data_rva
    image = bytearray(ext.get_memory_mapped_image())
    image.extend(b"\0" * max(0, table_rva - len(image)))
    struct.pack_into("<Q", image, exports["xunlu_config"] - delta,
                     exports["xunlu_config"])
    unwind = [(entry.struct.BeginAddress, entry.struct.EndAddress,
               entry.struct.UnwindData) for entry in pe.DIRECTORY_ENTRY_EXCEPTION]
    for entry in ext.DIRECTORY_ENTRY_EXCEPTION:
        x = entry.struct
        assert ext.get_data(x.UnwindData, 1)[0] >> 3 == 0
        unwind.append((delta + x.BeginAddress, delta + x.EndAddress,
                       delta + x.UnwindData))
    unwind.sort()
    assert all(a[1] <= b[0] for a, b in zip(unwind, unwind[1:]))
    table = b"".join(struct.pack("<III", *entry) for entry in unwind)
    sections = [
        (b".xlcode", 0, data_rva, bytes(image[:data_rva]), 0x60000020),
        (b".xldata", data_rva, table_rva - data_rva,
         bytes(image[data_rva:table_rva]), 0xC0000040),
        (b".xltable", table_rva, len(table), table, 0x40000040),
    ]
    output = bytearray(raw)
    header = pe.sections[-1].get_file_offset() + 40
    assert header + len(sections) * 40 <= pe.OPTIONAL_HEADER.SizeOfHeaders
    for index, (name, rva, virtual_size, content, flags) in enumerate(sections):
        offset = align(len(output), pe.OPTIONAL_HEADER.FileAlignment)
        output.extend(b"\0" * (offset - len(output)))
        length = align(len(content), pe.OPTIONAL_HEADER.FileAlignment)
        output.extend(content + b"\0" * (length - len(content)))
        struct.pack_into("<8sIIIIIIHHI", output, header + index * 40,
                         name, virtual_size, delta + rva, length,
                         offset, 0, 0, 0, 0, flags)

    patches = []

    def patch(rva, replacement, reason, expected=None):
        offset = pe.get_offset_from_rva(rva)
        before = raw[offset:offset + len(replacement)]
        if expected is not None:
            assert before == expected, (hex(rva), before.hex(), expected.hex())
        assert len(before) == len(replacement)
        output[offset:offset + len(replacement)] = replacement
        patches.append(dict(rva=hex(rva), before=before.hex(),
                            after=replacement.hex(), reason=reason))

    def setfield(obj, name, value, fmt="I"):
        struct.pack_into("<" + fmt, output, obj.get_field_absolute_offset(name), value)

    setfield(pe.FILE_HEADER, "NumberOfSections", pe.FILE_HEADER.NumberOfSections + 3, "H")
    setfield(pe.OPTIONAL_HEADER, "SizeOfImage", align(delta + table_rva + len(table), 4096))
    setfield(pe.OPTIONAL_HEADER, "SizeOfCode", pe.OPTIONAL_HEADER.SizeOfCode + data_rva)
    setfield(pe.OPTIONAL_HEADER, "SizeOfInitializedData",
             pe.OPTIONAL_HEADER.SizeOfInitializedData + table_rva - data_rva
             + align(len(table), 512))
    setfield(pe.OPTIONAL_HEADER.DATA_DIRECTORY[3], "VirtualAddress", delta + table_rva)
    setfield(pe.OPTIONAL_HEADER.DATA_DIRECTORY[3], "Size", len(table))
    callsites = {
        0x28B5F6: (0x234980, "xunlu_route"),
        0x28B8D2: (0x234980, "xunlu_route"),
        0x381199: (0x234980, "xunlu_route"),
        0x116F6D: (0xCBAD0, "xunlu_world"),
        0x119146: (0xCC720, "xunlu_mini"),
    }
    for site, (original, name) in callsites.items():
        replacement = b"\xE8" + struct.pack("<i", exports[name] - site - 5)
        expected = b"\xE8" + struct.pack("<i", original - site - 5)
        patch(site, replacement, f"frame route adapter {name}", expected)

    disabled = {
        0x434F0: "key binding evaluator", 0x5FD0: "manual routing modifier",
        0xE83D0: "manual keyboard observer", 0xE8650: "manual mouse capture",
        0x11530: "manual input hook installer", 0xFD700: "world trail runtime",
        0x106810: "automatic movement and camera", 0x60A0: "synthetic key emitter",
    }
    function_starts = {e.struct.BeginAddress for e in pe.DIRECTORY_ENTRY_EXCEPTION}
    for rva, reason in disabled.items():
        assert rva in function_starts
        patch(rva, b"\x31\xC0\xC3", f"disable {reason}")

    ini_rva, default, embedded, ini = restricted_ini(pe)
    patch(ini_rva, embedded, "restricted embedded default", default)
    rebuilt = pefile.PE(data=bytes(output))
    setfield(rebuilt.OPTIONAL_HEADER, "CheckSum", rebuilt.generate_checksum())
    final = bytes(output)
    rebuilt = pefile.PE(data=final)
    assert rebuilt.FILE_HEADER.NumberOfSections == pe.FILE_HEADER.NumberOfSections + 3
    assert rebuilt.OPTIONAL_HEADER.DATA_DIRECTORY[3].Size == len(table)
    assert rebuilt.get_data(ini_rva, len(embedded)) == embedded
    (BUILD / "XunLu.asi").write_bytes(final)
    (BUILD / "XunLu.ini").write_bytes(ini)
    manifest = dict(version="0.2.2-prototype", game_sha256=GAME_HASH,
                    source_sha256=ORIGINAL_HASH, asi_sha256=sha(final),
                    ini_sha256=sha(ini), extension_sha256=sha(helper.read_bytes()),
                    extension_source_sha256=sha((MOD / "src/connector_812.cpp").read_bytes()),
                    original_size=len(raw), final_size=len(final),
                    delta=delta, exports=exports, patches=patches,
                    status="offline prototype only; game loading and visuals unverified")
    (BUILD / "patch-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in
                      ("version", "asi_sha256", "ini_sha256", "final_size")},
                     indent=2))


if __name__ == "__main__":
    main()
