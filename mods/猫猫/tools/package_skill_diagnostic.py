"""Validate and bundle the research-only skill observer for manual DMM testing."""

import hashlib
import json
import zipfile
from pathlib import Path

import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
ASI = ROOT / "build/skill-diagnostic/MaoMao.asi"
OUT = ROOT / "research/skill-diagnostic"
ZIP = OUT / "猫猫-技能路径诊断3-2850.zip"
EXPECTED_EXE = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
SITES = {
    0x2B24779: "48895c240844894c2420",
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    raise SystemExit("Diagnostic packaging suspended: v2 and v3 both exited during game startup")
    assert sha256(EXE) == EXPECTED_EXE, "Unexpected game EXE"
    exe = pefile.PE(str(EXE), fast_load=True)
    for rva, signature in SITES.items():
        expected = bytes.fromhex(signature)
        assert exe.get_data(rva, len(expected)) == expected, hex(rva)

    dll = pefile.PE(str(ASI))
    assert dll.FILE_HEADER.Machine == 0x8664, "ASI is not x64"
    assert dll.FILE_HEADER.Characteristics & 0x2000, "ASI is not a DLL"
    exports = {item.name for item in dll.DIRECTORY_ENTRY_EXPORT.symbols if item.name}
    assert b"MaoMaoDiagnosticStatus" in exports

    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.write(ASI, "MaoMao.asi")
    with zipfile.ZipFile(ZIP) as archive:
        assert archive.namelist() == ["MaoMao.asi"]
        assert archive.testzip() is None
        assert hashlib.sha256(archive.read("MaoMao.asi")).hexdigest() == sha256(ASI)
    zip_hash = sha256(ZIP)
    (OUT / (ZIP.name + ".sha256")).write_text(f"{zip_hash}  {ZIP.name}\n", encoding="utf-8")
    report = {
        "kind": "research-only single-hook skill diagnostic v3, not a functional MaoMao release",
        "game_exe_sha256": EXPECTED_EXE,
        "asi_sha256": sha256(ASI),
        "zip_sha256": zip_hash,
        "zip_entry": "MaoMao.asi",
        "validated_hook_rvas": [hex(rva) for rva in SITES],
        "game_test": "pending",
    }
    (OUT / "VALIDATION.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
