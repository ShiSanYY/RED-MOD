"""Read-only ownership audit for hooks in an already running Crimson Desert process."""

from __future__ import annotations

import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import zipfile

import pefile


ROOT = Path(__file__).resolve().parents[2]
STATIC_REPORT = ROOT / "research" / "offline-conflicts-2026-09-15" / "AUDIT.json"
OUT = ROOT / "research" / "offline-conflicts-2026-09-15" / "LIVE-AUDIT.json"
K = c.WinDLL("kernel32", use_last_error=True)
INVALID = c.c_void_p(-1).value


class ProcessEntry(c.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
                ("heap", c.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
                ("name", w.WCHAR * 260)]


class ModuleEntry(c.Structure):
    _fields_ = [("size", w.DWORD), ("module", w.DWORD), ("pid", w.DWORD),
                ("global_usage", w.DWORD), ("process_usage", w.DWORD),
                ("base", c.c_void_p), ("image_size", w.DWORD), ("handle", w.HMODULE),
                ("name", w.WCHAR * 256), ("path", w.WCHAR * 260)]


K.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
K.CreateToolhelp32Snapshot.restype = w.HANDLE
K.CloseHandle.argtypes = [w.HANDLE]
K.Process32FirstW.argtypes = [w.HANDLE, c.POINTER(ProcessEntry)]
K.Process32NextW.argtypes = [w.HANDLE, c.POINTER(ProcessEntry)]
K.Module32FirstW.argtypes = [w.HANDLE, c.POINTER(ModuleEntry)]
K.Module32NextW.argtypes = [w.HANDLE, c.POINTER(ModuleEntry)]
K.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
K.OpenProcess.restype = w.HANDLE
K.ReadProcessMemory.argtypes = [w.HANDLE, c.c_void_p, c.c_void_p, c.c_size_t,
                                c.POINTER(c.c_size_t)]


def snapshot(kind: int, pid: int = 0):
    handle = K.CreateToolhelp32Snapshot(kind, pid)
    if handle == INVALID:
        raise c.WinError(c.get_last_error())
    return handle


def process_id() -> int:
    handle = snapshot(2)
    entry = ProcessEntry()
    entry.size = c.sizeof(entry)
    matches = []
    try:
        ok = K.Process32FirstW(handle, c.byref(entry))
        while ok:
            if entry.name.lower() == "crimsondesert.exe":
                matches.append(entry.pid)
            ok = K.Process32NextW(handle, c.byref(entry))
    finally:
        K.CloseHandle(handle)
    if len(matches) != 1:
        raise RuntimeError(f"expected one game process, found {matches}")
    return matches[0]


def modules(pid: int) -> list[dict]:
    handle = snapshot(0x18, pid)
    entry = ModuleEntry()
    entry.size = c.sizeof(entry)
    rows = []
    try:
        ok = K.Module32FirstW(handle, c.byref(entry))
        while ok:
            rows.append({"name": entry.name, "path": entry.path, "base": int(entry.base),
                         "size": int(entry.image_size)})
            ok = K.Module32NextW(handle, c.byref(entry))
    finally:
        K.CloseHandle(handle)
    return rows


def owner(address: int, loaded: list[dict]) -> str | None:
    for item in loaded:
        if item["base"] <= address < item["base"] + item["size"]:
            return item["name"]
    return None


def read(handle, address: int, size: int) -> bytes:
    buffer = c.create_string_buffer(size)
    done = c.c_size_t()
    if not K.ReadProcessMemory(handle, address, buffer, size, c.byref(done)) or done.value != size:
        raise c.WinError(c.get_last_error())
    return buffer.raw


def jump_target(handle, address: int, raw: bytes) -> int | None:
    if len(raw) >= 5 and raw[0] == 0xE9:
        return address + 5 + struct.unpack_from("<i", raw, 1)[0]
    if len(raw) >= 6 and raw[:2] == b"\xff\x25":
        pointer = address + 6 + struct.unpack_from("<i", raw, 2)[0]
        return struct.unpack("<Q", read(handle, pointer, 8))[0]
    return None


def packaged_asi_hashes() -> dict[str, dict]:
    result = {}
    report = json.loads(STATIC_REPORT.read_text("utf-8"))
    for mod, package in report["packages"].items():
        with zipfile.ZipFile(ROOT / package["package"]) as archive:
            name = package["asi"][0]
            result[name.lower()] = {"mod": mod, "sha256": hashlib.sha256(archive.read(name)).hexdigest()}
    return result


def exported_atomic_rva(path: str, export_name: bytes) -> int:
    """Resolve a tiny `mov eax,[rip+rel32]` status export without executing it."""
    module = pefile.PE(path)
    symbol = next(item for item in module.DIRECTORY_ENTRY_EXPORT.symbols
                  if item.name == export_name)
    code = module.get_data(symbol.address, 16)
    marker = code.find(b"\x8b\x05")
    if marker < 0:
        raise RuntimeError(f"unsupported status export encoding: {export_name!r}")
    displacement = struct.unpack_from("<i", code, marker + 2)[0]
    return symbol.address + marker + 6 + displacement


def main():
    static = json.loads(STATIC_REPORT.read_text("utf-8"))
    pid = process_id()
    loaded = modules(pid)
    game = next(item for item in loaded if item["name"].lower() == "crimsondesert.exe")
    pe = pefile.PE(static["game_exe"], fast_load=True)
    process = K.OpenProcess(0x0010, False, pid)  # PROCESS_VM_READ only
    if not process:
        raise c.WinError(c.get_last_error())
    try:
        sites = []
        for row in static["hook_sites"]:
            rva = int(row["rva"], 16)
            size = row["audit_bytes"]
            live = read(process, game["base"] + rva, max(size, 16))
            original = pe.get_data(rva, max(size, 16))
            target = jump_target(process, game["base"] + rva, live)
            sites.append({**row, "modified": live[:size] != original[:size],
                          "live_prefix": live[:size].hex(), "original_prefix": original[:size].hex(),
                          "jump_target": hex(target) if target else None,
                          "jump_target_owner": owner(target, loaded) if target else None})
        slots = []
        for rva, kind in [(0x5A49F08, "meditation clock vtable"),
                          (0x50DE6A8, "meditation input GetButton"),
                          (0x50DE728, "meditation input GetButtonDown"),
                          (0x50DE930, "meditation input GetAction")]:
            value = struct.unpack("<Q", read(process, game["base"] + rva, 8))[0]
            original = int.from_bytes(pe.get_data(rva, 8), "little")
            slots.append({"rva": hex(rva), "kind": kind, "value": hex(value),
                          "owner": owner(value, loaded), "changed_from_disk": value != original})
        survival_module = next(item for item in loaded
                               if item["name"].lower() == "shengcunhelengque.asi")
        init_rva = exported_atomic_rva(survival_module["path"],
                                       b"CrimsonSurvivalInitializationResult")
        survival_initialization = struct.unpack(
            "<I", read(process, survival_module["base"] + init_rva, 4))[0]
        retired_rva = 0x1713090
        live = read(process, game["base"] + retired_rva, 16)
        original = pe.get_data(retired_rva, 16)
        target = jump_target(process, game["base"] + retired_rva, live)
        retired_overlap = any(
            retired_rva < int(row["end_exclusive"], 16)
            and int(row["rva"], 16) < retired_rva + 16
            for row in static["hook_sites"]
        )
        retired = {"module": "YuanSuMianYi.asi", "rva": hex(retired_rva),
                   "modified": live[:5] != original[:5],
                   "jump_target_owner": owner(target, loaded) if target else None,
                   "overlaps_current_project_site": retired_overlap}
    finally:
        K.CloseHandle(process)
    expected = packaged_asi_hashes()
    asi = []
    for item in loaded:
        if not item["name"].lower().endswith(".asi"):
            continue
        digest = hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest()
        package = expected.get(item["name"].lower())
        asi.append({"name": item["name"], "path": item["path"], "sha256": digest,
                    "current_project_release": bool(package and package["sha256"] == digest),
                    "project_mod": package["mod"] if package else None})
    report = {"scope": "read-only audit of the already running game process",
              "observed_at_utc": datetime.now(timezone.utc).isoformat(), "pid": pid,
              "loaded_asi": asi, "known_project_sites": sites, "pointer_slots": slots,
              "survival_initialization_result": survival_initialization,
              "retired_elemental_immunity": retired,
              "limits": "CrimsonRoute is third-party and its complete internal patch manifest is unavailable."}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {"pid": pid, "loaded_asi": len(asi),
               "current_project_releases_loaded": sum(x["current_project_release"] for x in asi),
               "known_sites_modified": sum(x["modified"] for x in sites),
               "known_sites_total": len(sites), "pointer_slots": slots,
               "survival_initialization_result": survival_initialization,
               "retired_elemental_immunity": retired}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
