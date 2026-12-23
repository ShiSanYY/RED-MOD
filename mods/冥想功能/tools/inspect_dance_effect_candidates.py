"""List effect-related strings in verified project copies; never edit sequences."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    catalog = json.loads((ROOT / 'research/gameplay_dance_catalog.json').read_text())
    output = []
    for pair in catalog['pairs']:
        for item in pair['files']:
            path = (ROOT / item['file']).resolve()
            if not path.is_relative_to(ROOT / 'research/extracted') or path.stat().st_size > 1024 * 1024:
                raise ValueError('Only bounded extracted project copies are supported')
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != item['sha256']:
                raise ValueError('Extracted sequence hash changed')
            found = [{'offset': hex(match.start()), 'text': match.group().decode('ascii')}
                     for match in re.finditer(rb'[ -~]{5,}', data)
                     if re.search(rb'effect|particle|trail|weapon', match.group(), re.I)]
            output.append({'variant': pair['variant'], 'file': item['file'], 'matches': found})
    report = {'scope': 'String candidates only, not decoded instances, weapon ownership, or a verified independent effect switch.',
              'game_process_accessed': False, 'game_files_written': False, 'files': output}
    path = ROOT / 'research/dance_effect_candidates_87.json'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(path), 'candidate_strings': sorted({m['text'] for f in output for m in f['matches']})}, indent=2))


if __name__ == '__main__':
    main()
