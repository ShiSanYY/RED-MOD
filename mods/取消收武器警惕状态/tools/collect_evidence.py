"""Read existing research and copy relevant evidence into this mod only."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / '冥想功能'
OUT = ROOT / 'research'
OUT.mkdir(exist_ok=True)
records = json.loads((SOURCE / 'research/resource_strings.json').read_text(encoding='utf-8'))
results = []
for record in records:
    if not re.search(r'(basic_lower|basic_upper|weaponin)', record['file'], re.I):
        continue
    hits = [s for s in record['strings'] if re.search(r'alert|weaponin|weaponout|battle|combat', s['text'], re.I)]
    if not hits:
        continue
    source = (SOURCE / record['file']).resolve()
    if not source.is_relative_to(SOURCE.resolve()):
        raise ValueError('Unexpected source path')
    relative = Path(record['file']).relative_to('research')
    target = (OUT / relative).resolve()
    if not target.is_relative_to(OUT.resolve()):
        raise ValueError('Output escapes research directory')
    target.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    target.write_bytes(data)
    assert hashlib.sha256(target.read_bytes()).digest() == hashlib.sha256(data).digest()
    results.append({'source': str(source), 'copy': str(target.relative_to(ROOT)),
                    'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'matches': hits})
(OUT / 'alert_evidence.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'{len(results)} resource copies verified; {sum(len(r["matches"]) for r in results)} matching strings')
