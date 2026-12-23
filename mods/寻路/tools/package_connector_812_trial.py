"""Verify and package the 8.1.2-derived 2976 test ASI in the central folder."""

from pathlib import Path
import hashlib
import json
import os
import zipfile

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
BUILD = MOD / "build/reuse-8.1.2"
RESEARCH = MOD / "research/original-8.1.2"
DELIVERY = ROOT / "安装包"
NAME = "寻路-0.2.2-2976-测试-DMM.zip"
OLD_NAME = "寻路-0.2.1-2976-测试-DMM.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    manifest = json.loads((BUILD / "patch-manifest.json").read_text("utf-8"))
    tests = json.loads((RESEARCH / "CONNECTOR-TESTS.json").read_text("utf-8"))
    assert manifest["version"] == "0.2.2-prototype"
    assert manifest["game_sha256"] == (
        "57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7")
    assert tests["offline_passed"] and len(tests["checks"]) >= 88
    assert all(check["passed"] for check in tests["checks"])
    assert tests["asi_sha256"] == manifest["asi_sha256"]
    asi = (BUILD / "XunLu.asi").read_bytes()
    ini = (BUILD / "XunLu.ini").read_bytes()
    original = (RESEARCH / "CrimsonRoute.asi").read_bytes()
    assert sha(asi) == manifest["asi_sha256"]
    assert sha(ini) == manifest["ini_sha256"]
    assert sha(original) == manifest["source_sha256"]
    assert asi != original and len(asi) > len(original)
    assert b"Renderer=Present" in ini
    assert b"[AutoMove]\r\nEnabled=0" in ini
    assert b"[WorldRoute]\r\nEnabled=0" in ini
    assert b"[Routing]\r\nRoadPreference=" in ini
    assert b"AutomaticRouting=1" in ini
    assert b"XunLu 0.2.2" in asi and b"XunLu 0.2.2" in ini

    note = (
        "寻路 0.2.2 / 游戏 1.0.0.2976 测试包\n"
        "基于用户提供的 CrimsonRoute 8.1.2 制作，保留原版低延迟地图绘制。\n"
        "仅提供大小地图道路实线及道路两端至人物/目标的细直虚线；虚线只提示方向。\n"
        "在 DMM 停用旧 XunLu 和原 CrimsonRoute，导入本 ZIP、启用并挂载，由您自行重启游戏。\n"
        "请检查：读档时追踪任务目标、地图点选建筑目标、拖动大地图、小地图、取消目标。\n"
        "游戏画面与组合效果尚未验收。异常时保留运行日志，DMM 停用本包可撤销。\n"
        "XunLu.asi 与 XunLu.ini 须同名并成对安装；助手未写入游戏目录。\n"
    ).encode("utf-8-sig")
    attribution = (
        "CrimsonRoute 8.1.2 original ASI by dofo7777.\n"
        "Original binary SHA256: " + manifest["source_sha256"] + "\n"
        "The user states they obtained the original author's permission to use the"
        " code and implementation in this project.\n"
        "XunLu changes: restricted feature configuration, road start/end connector"
        " logic, and version-specific callsite adaptation.\n"
        "This is a derivative binary, not an independently reimplemented renderer.\n"
    ).encode("utf-8")
    entries = {"XunLu.asi": asi, "XunLu.ini": ini,
               "使用说明.txt": note, "SOURCE-NOTICE.txt": attribution}
    assert all(not name.endswith(".ini") or name == "XunLu.ini" for name in entries)
    stage = BUILD / "delivery-0.2.2"
    stage.mkdir(parents=True, exist_ok=True)
    for name, data in entries.items():
        (stage / name).write_bytes(data)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    destination = DELIVERY / NAME
    pending = BUILD / (NAME + ".pending")
    with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=9) as output:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 24, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(info, data)
    with zipfile.ZipFile(pending) as checked:
        assert checked.testzip() is None
        assert checked.namelist() == sorted(entries)
        assert all(checked.read(name) == data for name, data in entries.items())
    os.replace(pending, destination)
    zip_hash = sha(destination.read_bytes())
    sidecar = destination.with_suffix(".zip.sha256")
    sidecar.write_text(zip_hash + "  " + NAME + "\n", encoding="utf-8")
    with zipfile.ZipFile(destination) as checked:
        assert checked.testzip() is None
        assert all(checked.read(name) == data for name, data in entries.items())
    assert sidecar.read_text("utf-8").split()[0] == sha(destination.read_bytes())

    previous = DELIVERY / OLD_NAME
    previous_sha = previous.with_suffix(".zip.sha256")
    if previous.exists() or previous_sha.exists():
        assert previous.is_file() and previous_sha.is_file()
        assert previous_sha.read_text("utf-8-sig").split()[0] == sha(previous.read_bytes())
        assert previous.resolve().parent == DELIVERY.resolve()
        assert previous_sha.resolve().parent == DELIVERY.resolve()
        previous.unlink()
        previous_sha.unlink()
    report = dict(version="0.2.2", original_sha256=manifest["source_sha256"],
                  asi_sha256=manifest["asi_sha256"], ini_sha256=manifest["ini_sha256"],
                  zip_sha256=zip_hash, package=str(destination),
                  entries={name: sha(data) for name, data in entries.items()},
                  offline_checks=len(tests["checks"]), game_loading_verified=False,
                  visuals_verified=False, quest_target_verified=False,
                  building_target_verified=False, drag_latency_verified=False,
                  deployed_by_assistant=False, prior_package_removed=True)
    (RESEARCH / "TEST-DELIVERY-0.2.2.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
