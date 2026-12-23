"""Summarize extracted Visione gimmick sequence string pools (project copies only)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/vendor'))
import cdmw.core.prefab_binary as prefab


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    folder = ROOT / 'research/assets/sequencer/baseseq/gimmickcalledseq'
    for path in sorted(folder.glob('gimmick_visione_0*.paseq')):
        data = path.read_bytes()
        reader = prefab._Reader(data[16:])
        reader.pos = 18
        types = prefab._read_types(reader, reader.u16())
        assert reader.u32() == 0
        count = reader.u32()
        strings = []
        for _ in range(count):
            index = reader.u32()
            strings.append((index, reader.text()))
        print(path.name, 'types', len(types), 'strings', len(strings))
        for index, value in strings:
            if any(term in value.lower() for term in
                   ('0354', 'visione', 'helm', 'prefab', 'model', 'attach', 'readmemory')):
                print(index, value)


if __name__ == '__main__':
    main()
