"""Package a diagnostic-only ASI for DMM; leave the formal release untouched."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/mounted-diagnostic-1.0.5"
SRC = ROOT / "src/mounted-diagnostic-1.0.5"
ASI = BUILD / "HuoQiangMianZhuangDan.asi"
ZIP = BUILD / "火枪免装弹-1.0.5-诊断-2850-DMM.zip"
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    record = json.loads((BUILD / "BUILD.json").read_text(encoding="utf-8"))
    assert record["diagnostic_only"] and record["release_test"] == "passed"
    assert record["asi_sha256"] == sha(ASI)
    assert all(sha(SRC / name) == digest for name, digest in record["source_sha256"].items())
    description = (
        "火枪免装弹 1.0.5 诊断包（非正式修复版）\n"
        "适配游戏 1.0.0.2850。此包保留 1.0.5 原有功能，只增加内存中的判定关口计数，\n"
        "不会自行生成日志或改动存档。骑马装填问题尚未修复。\n\n"
        "安装：关闭游戏，在 DMM 禁用原火枪免装弹包，仅导入并启用本 ZIP；挂载后重启游戏。\n"
        "测试：克里夫骑马使用普通火枪，连续射击约 20 秒。\n"
        "撤销：关闭游戏，在 DMM 禁用本诊断包，重新挂载。\n"
        "请勿同时启用正式包和诊断包；两者的 ASI 文件名相同。\n"
        "诊断计数需由项目内只读脚本读取；详见本 Mod 的 research/mounted-2026-09-14/。\n"
    ).encode("utf-8-sig")
    entries = {"HuoQiangMianZhuangDan.asi": ASI.read_bytes(), "使用说明.txt": description}
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 14, 0, 0, 0))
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
              "asi_sha256": record["asi_sha256"], "entries": {name: hashlib.sha256(data).hexdigest() for name, data in entries.items()},
              "diagnostic_only": True, "game_files_written": False}
    (BUILD / "PACKAGE.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
