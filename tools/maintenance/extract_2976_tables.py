"""Read four current game tables for the two active data-only Mods."""

from pathlib import Path
import dataclasses
import hashlib
import json
import sys


ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert')
sys.path[:0] = [str(ROOT / 'mods/冥想功能/tools'),
                str(ROOT / 'mods/冥想功能/research/third_party/crimson-desert-unpacker/python')]
from pamt_readonly import parse_pamt
from paz_crypto import decrypt, lz4_decompress


TARGETS = {
    'gamedata/binarystaticinfo__/bin/questinfo.staticinfobody': '随机事件',
    'gamedata/binarystaticinfo__/bin/questinfo.staticinfoheader': '随机事件',
    'gamedata/binarystaticinfo__/bin/conditioninfo.staticinfobody': '取消宠物自动拾取',
    'gamedata/binarystaticinfo__/bin/conditioninfo.staticinfoheader': '取消宠物自动拾取',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    exe = GAME / 'bin64/CrimsonDesert.exe'
    assert sha(exe.read_bytes()) == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    index = GAME / '0008/0.pamt'
    found = {}
    for entry in parse_pamt(index, index.parent):
        if entry.path not in TARGETS:
            continue
        assert entry.path not in found and max(entry.comp_size, entry.orig_size) < 64 * 1024 * 1024
        archive = Path(entry.paz_file)
        with archive.open('rb') as f:
            f.seek(entry.offset)
            data = f.read(entry.comp_size)
        assert len(data) == entry.comp_size
        if entry.flags >> 20 == 3:
            data = decrypt(data, Path(entry.path).name)
        else:
            assert entry.flags >> 20 == 0
        if entry.comp_size != entry.orig_size:
            assert (entry.flags >> 16) & 15 == 2
            data = lz4_decompress(data, entry.orig_size)
        assert len(data) == entry.orig_size
        mod = ROOT / 'mods' / TARGETS[entry.path]
        out = mod / 'research/update-2976'
        out.mkdir(parents=True, exist_ok=True)
        (out / Path(entry.path).name).write_bytes(data)
        found[entry.path] = {**dataclasses.asdict(entry), 'sha256': sha(data)}
    assert set(found) == set(TARGETS)
    for name in set(TARGETS.values()):
        rows = [found[p] for p, mod in TARGETS.items() if mod == name]
        out = ROOT / 'mods' / name / 'research/update-2976/EXTRACTION.json'
        out.write_text(json.dumps({'game_sha256': sha(exe.read_bytes()),
                                   'index_sha256': sha(index.read_bytes()), 'assets': rows,
                                   'game_files_written': False}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({p: r['sha256'] for p, r in found.items()}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
