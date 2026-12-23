"""Promote the tested 1.0.5 build through the canonical DMM packager."""
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
BUILD = ROOT / "build/mounted-1.0.5"
BASELINE = ROOT / "build/pinyin-release"
BACKUP = ROOT / "build/before-mounted-1.0.5"
ASI = BUILD / "HuoQiangMianZhuangDan.asi"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    record = json.loads((BUILD / "BUILD.json").read_text(encoding="utf-8"))
    assert record["version"] == "1.0.5" and record["release_test"] == "passed" and record["asi_sha256"] == sha(ASI)
    assert all(sha(ROOT / "src/mounted-1.0.5" / name) == digest
               for name, digest in record["source_sha256"].items())
    old = json.loads((BASELINE / "INPUT.json").read_text(encoding="utf-8"))
    assert all(sha(BASELINE / "payload" / name) == digest for name, digest in old["entries"].items())
    assert not BACKUP.exists()
    shutil.copytree(BASELINE, BACKUP)
    old_asi = next(name for name in old["entries"] if name.endswith(".asi"))
    shutil.copyfile(ASI, BASELINE / "payload" / old_asi)
    updated = {**old, "source": str(ASI.relative_to(ROOT)), "source_sha256": record["asi_sha256"],
               "evidence": str((BUILD / "BUILD.json").relative_to(ROOT)),
               "previous_baseline": str(BACKUP.relative_to(ROOT)), "gameplay_verified": False,
               "entries": {name: sha(BASELINE / "payload" / name) for name in old["entries"]}}
    (BASELINE / "INPUT.json").write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")
    module_path = PROJECT / "tools/maintenance/repackage_pinyin.py"
    spec = importlib.util.spec_from_file_location("repackage_pinyin", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert next(s for s in module.SPECS if s[0] == "火枪免装弹")[2] == "1.0.5"
    module.main("火枪免装弹")

if __name__ == "__main__":
    main()
