"""Promote the ten accepted 2976 test ZIPs without changing runtime files."""
from pathlib import Path
import hashlib
import json
import os
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DELIVERY = ROOT / "安装包"
REPORT = ROOT / "research/update-2976/FORMAL-PROMOTION.json"
SPECS = {
    "滑翔弓模型修复-1.0.4": "7a6e459e51b6b8baaddfe7d6ed5ae675805908a48c5513bdf6afe2c8e201106e",
    "火枪免装弹-1.0.9": "feecb63fce70a1b22cac95616a0a5074a27908ddc1f87729cf4b5c161b4ba099",
    "冥想-1.7.22": "a90fe30f2a9c1a937d7a8663f667364d8cda53e325f8de1a180cd679ac94a4d5",
    "取消收武器警戒-1.0.6": "78c19271526db553546dcf79844c8e5e4c408963facac016ddb9a49f0bbacbcc",
    "提灯按需隐藏-1.0.10": "7a30888eec7bbf36f9d01b749472ac52641d582aee49ce7a081f5c4d8d265418",
    "无限生存-1.0.10": "3d1e5f36a0046e70e2a2da0da191b5df303d7310a16ef157b3e2c6f472f0df65",
    "猫猫-0.2.3": "5b7a38f8b03f1a5d617cc895ef35ada2b996cb149dcaef37998ee06169e5b571",
    "全技能满级与派遣解限-0.3.10": "653e68bdccbef5ac0f6778d362ee724338e8889edd29748df1ea35396cf812ff",
    "马上武器安放-0.2.20": "a539775782ed75c7ea3047364ef2a0a9cd555694111d345248e1148bd2e48860",
    "比吉奥内模型替换-0.6.8": "c6f9047a69fa1d48cd76fbd058d260e4e373764956feca9e3d173f248fe3f4c7",
}
XUNLU = "寻路-0.2.2-2976-测试-DMM.zip"
XUNLU_SHA = "16af5f238bae4136c81e4b0287041e6b8f22f83add60261ffc335920dea5b7fa"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_zip(path, expected):
    assert path.is_file() and path.resolve().parent == DELIVERY.resolve()
    assert sha(path.read_bytes()) == expected, path
    assert path.with_suffix(".zip.sha256").read_text("utf-8-sig").split()[0] == expected
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert names and len(names) == len(set(names))
        assert all(not n.startswith("/") and ".." not in n.split("/") and "\\" not in n
                   for n in names)
        return {n: archive.read(n) for n in names}


def make_formal(name, version, source):
    asi = [n for n in source if n.lower().endswith(".asi")]
    ini = [n for n in source if n.lower().endswith(".ini")]
    assert len(asi) == 1 and all(n == asi[0][:-4] + ".ini" for n in ini)
    assert "使用说明.txt" in source
    entries = source.copy()
    entries["使用说明.txt"] = (
        f"{name} {version} / 游戏 1.0.0.2976 正式版\n"
        "用户确认本轮测试没有问题；ASI、配置和游戏资源与测试包逐字节相同。\n"
        "已安装对应测试包且运行正常时，无需重装；请勿同时启用两包。\n"
        "新装时在 DMM 导入本 ZIP、启用并挂载，然后自行重启游戏。\n"
        f"ASI：{asi[0]}。卸载时在 DMM 停用并重新挂载。\n"
        "本次验收限于用户实际测试的场景，不自动涵盖全部角色和存档。\n"
    ).encode("utf-8-sig")
    manifest = "Resources/manifest.json"
    if manifest in entries:
        before = json.loads(source[manifest])
        assert before["game_build"] == "1.0.0.2976" and before["version"] == version
        files = before["files"]
        assert before["file_count"] == len(files)
        assert {"Resources/files/" + f["path"] for f in files} == {
            n for n in source if n.startswith("Resources/files/")}
        for item in files:
            data = source["Resources/files/" + item["path"]]
            assert len(data) == item["size"] and sha(data) == item["sha256"]
        after = before.copy()
        after["description"] = f"{name} {version}，游戏 1.0.0.2976 正式版。"
        entries[manifest] = (json.dumps(after, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        assert {k: v for k, v in before.items() if k != "description"} == {
            k: v for k, v in after.items() if k != "description"}
    runtime = {n: sha(data) for n, data in source.items()
               if n not in ("使用说明.txt", manifest)}
    assert all(sha(entries[n]) == value for n, value in runtime.items())
    return entries, asi[0], runtime


def write_zip(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=(2026, 9, 24, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, entries[name])
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and archive.namelist() == sorted(entries)
        assert all(archive.read(n) == data for n, data in entries.items())


def main():
    assert len(SPECS) == 10 and DELIVERY.is_dir()
    rows = []
    with tempfile.TemporaryDirectory(prefix="formal-2976-", dir=DELIVERY) as temp:
        for stem, expected in SPECS.items():
            name, version = stem.rsplit("-", 1)
            old = DELIVERY / f"{stem}-2976-测试-DMM.zip"
            new = DELIVERY / f"{stem}-2976-DMM.zip"
            assert not new.exists()
            original = check_zip(old, expected)
            entries, asi, runtime = make_formal(name, version, original)
            staged = Path(temp) / new.name
            write_zip(staged, entries)
            rows.append(dict(name=name, version=version, old=old, new=new,
                             staged=staged, source_sha256=expected, asi=asi,
                             runtime=runtime))
        xunlu = DELIVERY / XUNLU
        check_zip(xunlu, XUNLU_SHA)
        expected_tests = {row["old"].name for row in rows} | {XUNLU}
        expected_tests |= {p.name for p in DELIVERY.glob("翻找废案恢复-*-测试-DMM.zip")}
        assert {p.name for p in DELIVERY.glob("*-测试-DMM.zip")} == expected_tests
        releases = []
        for row in rows:
            os.replace(row["staged"], row["new"])
            formal_sha = sha(row["new"].read_bytes())
            row["new"].with_suffix(".zip.sha256").write_text(
                formal_sha + "  " + row["new"].name + "\n", encoding="utf-8")
            checked = check_zip(row["new"], formal_sha)
            assert all(sha(checked[n]) == h for n, h in row["runtime"].items())
            releases.append({
                "name": row["name"], "version": row["version"],
                "test_zip": str(row["old"].relative_to(ROOT)).replace("\\", "/"),
                "test_sha256": row["source_sha256"],
                "formal_zip": str(row["new"].relative_to(ROOT)).replace("\\", "/"),
                "formal_sha256": formal_sha,
                "asi": row["asi"], "asi_sha256": sha(checked[row["asi"]]),
                "runtime_entries_unchanged": row["runtime"],
            })
        for row in rows:
            check_zip(row["old"], row["source_sha256"])
            row["old"].unlink()
            row["old"].with_suffix(".zip.sha256").unlink()
        check_zip(xunlu, XUNLU_SHA)
        xunlu.unlink()
        xunlu.with_suffix(".zip.sha256").unlink()
    report = {
        "date": "2026-09-24", "game_build": "1.0.0.2976",
        "user_statement": "寻路mod不需要继续了，其他mod测试没有问题，可以作为正式版",
        "accepted_scope": "ten stable 2976 test packages; XunLu excluded; FanZhao 0.2.1 pending clarification",
        "packages": releases, "count": len(releases),
        "xunlu": {"development": "stopped", "test_zip_removed": XUNLU,
                  "test_sha256": XUNLU_SHA, "source_and_research_retained": True,
                  "dmm_installation_changed": False},
        "fan_zhao_0_2_1": "test package retained pending clarification",
        "game_files_written": False,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps({"formal_count": len(releases),
                      "formal": [r["formal_zip"] for r in releases],
                      "stopped": XUNLU}, ensure_ascii=False))


if __name__ == "__main__":
    main()
