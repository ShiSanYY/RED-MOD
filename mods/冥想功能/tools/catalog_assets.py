"""Read-only source inventory; parse ordinary index copies inside this mod.

No deployment, source mutations, process access or archive repacking.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"E:\Steam\steamapps\common\Crimson Desert").resolve()
from pamt_readonly import parse_pamt


def local(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT) or path.is_relative_to(GAME):
        raise ValueError('Output must stay inside the mod directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def main():
    candidates = []
    summaries = []
    terms = re.compile(r'resur|reviv|rebirth|respawn|meditat|sitdown|sit_down|sitting|sitidle|sit_idle|standup|stand_up|levelup|level_up|skillup|skill_up|skilllearn|awakening|sworddance', re.I)
    fields = ['group', 'index', 'path', 'paz_file', 'offset', 'comp_size', 'orig_size', 'flags']
    with local('research/asset_catalog.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for source in sorted(GAME.glob('[0-9][0-9][0-9][0-9]/*.pamt')):
            raw = source.read_bytes()
            copy = local('research/index_copies/' + source.parent.name + '/' + source.name)
            copy.write_bytes(raw)
            entries = parse_pamt(str(copy), paz_dir=str(source.parent))
            archives = {str(p):p.stat().st_size for p in source.parent.glob('*.paz')}
            invalid = 0
            count = 0
            for entry in entries:
                count += 1
                size = archives.get(entry.paz_file, 0)
                valid = entry.comp_size > 0 and entry.offset + entry.comp_size <= size
                if not valid:
                    invalid += 1
                    continue
                row = {'group': source.parent.name, 'index': source.name, **{k:getattr(entry,k) for k in fields[2:]}}
                writer.writerow(row)
                if terms.search(entry.path):
                    candidates.append(row)
            summaries.append({'source':str(source), 'sha256':hashlib.sha256(raw).hexdigest(), 'entries':count, 'invalid_entries':invalid})
            print(f'{source.parent.name}/{source.name}: {count} entries, {invalid} invalid', flush=True)
    local('research/catalog_summary.json').write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding='utf-8')
    local('research/animation_candidates.json').write_text(json.dumps(candidates, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Animation name candidates: {len(candidates)} (names only, not visual confirmation)')


if __name__ == '__main__':
    main()
