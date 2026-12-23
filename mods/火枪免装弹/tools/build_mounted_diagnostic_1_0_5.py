"""Build a counter-only diagnostic variant of 1.0.5 inside this Mod."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
OUT = ROOT / "build/mounted-diagnostic-1.0.5"
BASE = ROOT / "build/patch-coordination-1.0.2"
SRC = ROOT / "src/mounted-diagnostic-1.0.5"
ZIG = PROJECT / "mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe"

def run(name, argv):
    env = os.environ.copy()
    env["ZIG_GLOBAL_CACHE_DIR"] = str(ROOT / "build/zig-global-cache")
    env["ZIG_LOCAL_CACHE_DIR"] = str(ROOT / "build/zig-local-cache")
    result = subprocess.run(list(map(str, argv)), cwd=PROJECT, env=env, capture_output=True)
    (OUT / (name + ".log")).write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"{name} failed: {(result.stdout + result.stderr).decode('utf-8', 'replace')[-2500:]}")
    print(name, (result.stdout + result.stderr).decode("utf-8", "replace").strip())

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dependency = BASE / "dependency"
    assert (dependency / "process_patch_guard.hpp").exists()
    assert (BASE / "zydis.obj").exists()
    common = [ZIG, "c++", "-std=c++23", "-O2", "-Wall", "-Wextra", "-Werror",
              "-DZYDIS_STATIC_BUILD", "-I", dependency, "-I", SRC]
    objects = [dependency / "hook.obj", BASE / "zydis.obj"]
    run("release-test", common + [ROOT / "tests/mounted-diagnostic-1.0.5/release_tests.cpp",
                                  ROOT / "tests/game-2850/bridge_fixture.S", SRC / "native_bridge.S",
                                  *objects, "-lbcrypt", "-o", OUT / "release_tests.exe"])
    run("release-test-run", [OUT / "release_tests.exe"])
    asi = OUT / "HuoQiangMianZhuangDan.asi"
    run("compile-asi", common + ["-shared", SRC / "firearm_release.cpp", SRC / "native_bridge.S",
                                 *objects, "-lbcrypt", "-o", asi])
    record = {"version": "1.0.5-diagnostic", "game_build": "1.0.0.2850",
              "asi_sha256": hashlib.sha256(asi.read_bytes()).hexdigest(),
              "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.iterdir() if p.is_file()},
              "release_test": "passed", "gameplay_verified": False, "deployed": False,
              "diagnostic_only": True}
    (OUT / "BUILD.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
