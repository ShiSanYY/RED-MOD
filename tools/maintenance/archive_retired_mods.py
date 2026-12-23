"""Archive retired project mods, verify contents, then remove only their source folders."""

from pathlib import Path
import hashlib
import json
import shutil
import zipfile


ROOT = Path(__file__).resolve().parents[2]
SOURCES = ("体术与勇气动作", "元素免疫")
DEST = ROOT / "archive" / "retired-mods" / "2026-09-15"
SKIP_DIRS = {"zig-global-cache", "zig-local-cache", "dependency", "extracted"}
SKIP_SUFFIXES = {".pdb", ".obj", ".o", ".lib", ".exp", ".ilk", ".pch", ".tlog"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def keep(relative):
    parts = relative.parts
    if any(part in SKIP_DIRS for part in parts):
        return False
    if relative.suffix.lower() in SKIP_SUFFIXES:
        return False
    if relative.name == "CrimsonDesert.exe":
        return False
    return True


def archive(name):
    source = ROOT / "mods" / name
    assert source.resolve().parent == (ROOT / "mods").resolve()
    assert source.is_dir() and not source.is_symlink()
    target = DEST / (name + ".zip")
    manifest = {}
    omitted = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"Refusing link: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        if keep(relative):
            manifest[relative.as_posix()] = digest(path.read_bytes())
        else:
            omitted.append(relative.as_posix())
    assert manifest and "README.md" in manifest
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for relative in manifest:
            z.write(source / relative, relative)
        z.writestr("ARCHIVE-MANIFEST.json", json.dumps({
            "source": f"mods/{name}",
            "status": "retired by user on 2026-09-15",
            "files_sha256": manifest,
            "omitted_regenerable_or_game_copies": omitted,
        }, ensure_ascii=False, indent=2))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == set(manifest) | {"ARCHIVE-MANIFEST.json"}
        for relative, expected in manifest.items():
            assert digest(z.read(relative)) == expected, relative
    return {"source": str(source), "archive": str(target), "sha256": digest(target.read_bytes()),
            "kept_files": len(manifest), "omitted_files": len(omitted)}


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    results = [archive(name) for name in SOURCES]
    (DEST / "ARCHIVES.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for result in results:
        source = Path(result["source"])
        assert source.resolve().parent == (ROOT / "mods").resolve()
        shutil.rmtree(source)
        assert not source.exists()
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
