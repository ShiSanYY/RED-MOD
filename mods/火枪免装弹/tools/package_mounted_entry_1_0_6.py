"""Package a test-only direct-entry build without changing the formal dist."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/mounted-entry-1.0.6"
SRC = ROOT / "src/mounted-entry-1.0.6"
ASI = BUILD / "HuoQiangMianZhuangDan.asi"
ZIP = BUILD / "火枪免装弹-1.0.6-测试-2850-DMM.zip"
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    record = json.loads((BUILD / "BUILD.json").read_text(encoding="utf-8"))
    assert record["version"] == "1.0.6" and record["release_test"] == "passed"
    assert record["asi_sha256"] == sha(ASI)
    assert all(sha(SRC / name) == digest for name, digest in record["source_sha256"].items())
    description = (
        "火枪免装弹 1.0.6 游戏测试包\n"
        "适配游戏 1.0.0.2850。此包改用玩家上身播放叶的更新入口，\n"
        "严格限定克里夫当前骑马火枪状态和资源；游戏效果仍待测试，不是正式版。\n\n"
        "安装：自行关闭游戏，在 DMM 禁用旧火枪免装弹及诊断包，\n"
        "只导入并启用本 ZIP；挂载后重启游戏。\n"
        "测试：克里夫骑马用同一把普通火枪连续射击 2–3 次，\n"
        "观察装填等待、再次开火、弹药和伤害；随后步行射击对照。\n"
        "撤销：自行关闭游戏，在 DMM 禁用本包，重新挂载。\n"
        "本包没有 INI，不应修改手动存档。\n"
    ).encode("utf-8-sig")
    entries = {"HuoQiangMianZhuangDan.asi": ASI.read_bytes(), "使用说明.txt": description}
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 15, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(ZIP) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(entries)
        assert all(archive.read(name) == data for name, data in entries.items())
    digest = sha(ZIP)
    check = ZIP.with_suffix(".zip.sha256")
    check.write_text(f"{digest}  {ZIP.name}\n", encoding="utf-8")
    assert check.read_text(encoding="utf-8").split()[0] == sha(ZIP)
    output = {"package": str(ZIP.relative_to(ROOT)), "zip_sha256": digest,
              "asi_sha256": record["asi_sha256"],
              "entries": {name: hashlib.sha256(data).hexdigest() for name, data in entries.items()},
              "test_candidate": True, "gameplay_verified": False, "game_files_written": False}
    (BUILD / "PACKAGE.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
