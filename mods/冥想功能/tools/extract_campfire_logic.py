"""Extract exact native campfire chart and gimmick metadata from current index."""
import json
import re
from dataclasses import asdict
from pathlib import Path
from pamt_readonly import parse_pamt
import extract_selected

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/campfire-update'


def main():
    source = extract_selected.GAME / '0008/0.pamt'
    copy = OUT / '0008-0.pamt'
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_bytes(source.read_bytes())
    extract_selected.ROOT = OUT
    selected = []
    for entry in parse_pamt(copy, str(source.parent)):
        if not (entry.path.endswith('gimmick_craft_cook_campfire_05.binarygimmick') or
                entry.path.endswith(('gimmickinfo.staticinfobody', 'gimmickinfo.staticinfoheader'))):
            continue
        row = extract_selected.extract({'group': '0008', 'index': '0.pamt', **asdict(entry)})
        data = (OUT / row['output']).read_bytes()
        if entry.path.endswith('.binarygimmick'):
            row['strings'] = [m.group().decode('ascii') for m in re.finditer(rb'[\x20-\x7e]{4,200}', data)]
        selected.append(row)
    (OUT / 'native-logic.json').write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps([{'path': r['path'], 'strings': r.get('strings', [])} for r in selected], ensure_ascii=False))


if __name__ == '__main__':
    main()
