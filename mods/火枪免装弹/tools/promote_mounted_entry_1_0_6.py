"""Promote the user-tested 1.0.6 ASI through the canonical DMM packager."""
import hashlib
import importlib.util
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
BUILD = ROOT / "build/mounted-entry-1.0.6"
TEST_ZIP = BUILD / "火枪免装弹-1.0.6-测试-2850-DMM.zip"
BASELINE = ROOT / "build/pinyin-release"
BACKUP = ROOT / "build/before-mounted-1.0.6"
ASI = BUILD / "HuoQiangMianZhuangDan.asi"
TEST_ZIP_SHA256 = "d6ec35bb6de82268f10038ba6400dc6cc02b88d10cede932bbdd9b5ce249edd0"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    record = json.loads((BUILD / "BUILD.json").read_text(encoding="utf-8"))
    assert record["version"] == "1.0.6" and record["release_test"] == "passed"
    assert record["asi_sha256"] == sha(ASI)
    assert all(sha(ROOT / "src/mounted-entry-1.0.6" / name) == digest
               for name, digest in record["source_sha256"].items())
    assert sha(TEST_ZIP) == TEST_ZIP_SHA256
    with zipfile.ZipFile(TEST_ZIP) as archive:
        assert archive.testzip() is None
        assert archive.read("HuoQiangMianZhuangDan.asi") == ASI.read_bytes()

    old = json.loads((BASELINE / "INPUT.json").read_text(encoding="utf-8"))
    assert all(sha(BASELINE / "payload" / name) == digest
               for name, digest in old["entries"].items())
    assert not BACKUP.exists()
    old_asi = next(name for name in old["entries"] if name.endswith(".asi"))
    assert len(old["entries"]) == 1

    shutil.copytree(BASELINE, BACKUP)
    shutil.copyfile(ASI, BASELINE / "payload" / old_asi)
    updated = {**old,
               "source": str(ASI.relative_to(ROOT)),
               "source_sha256": record["asi_sha256"],
               "evidence": str((BUILD / "BUILD.json").relative_to(ROOT)),
               "previous_baseline": str(BACKUP.relative_to(ROOT)),
               "gameplay_verified": "Kliff ordinary musket mounted and on foot; mounted brief visual flash remains",
               "tested_zip_sha256": TEST_ZIP_SHA256,
               "entries": {name: sha(BASELINE / "payload" / name) for name in old["entries"]}}
    (BASELINE / "INPUT.json").write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")

    module_path = PROJECT / "tools/maintenance/repackage_pinyin.py"
    spec = importlib.util.spec_from_file_location("repackage_pinyin", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert next(item for item in module.SPECS if item[0] == "火枪免装弹")[2] == "1.0.6"
    module.main("火枪免装弹")


if __name__ == "__main__":
    main()
