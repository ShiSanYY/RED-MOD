"""Copy current index/slices to this research directory, then inspect copies only."""
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import re
from pamt_readonly import parse_pamt
import extract_selected

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/speed-effects-2850'
OUT.mkdir(parents=True, exist_ok=True)
extract_selected.ROOT = OUT
patterns = {
    '0000': re.compile(r'object/00_common/exterior/decopropf/cd_ex_dpf_camping_campfire_05\.pami$'),
    '0007': re.compile(r'(fx_buff_aura_a__meditation[12]|cdfx_tongbei_exp_e__(cast2|charactereffect_01)|fx_fire_wood_b__start1)\.pae$'),
    '0008': re.compile(r'gamedata/binarystaticinfo__/bin/effectinfo\.staticinfo(body|header)$'),
    '0010': re.compile(r'upperaction/1_pc/1_phm/basic_upper\.paac$'),
}
records = []
for group, pattern in patterns.items():
    source = extract_selected.GAME / group / '0.pamt'
    copy = OUT / f'{group}-0.pamt'
    copy.write_bytes(source.read_bytes())
    matches = [e for e in parse_pamt(copy, str(source.parent)) if pattern.search(e.path)]
    if len(matches) != (1 if group in ('0010','0000') else 5 if group=='0007' else 2):
        raise ValueError(f'Unexpected candidate count: {group}')
    for entry in matches:
        row = extract_selected.extract({'group': group, 'index': '0.pamt', **asdict(entry)})
        data = (OUT / row['output']).read_bytes()
        row['index_sha256'] = hashlib.sha256(copy.read_bytes()).hexdigest()
        row['strings'] = [{'offset': hex(m.start()), 'text': m.group().decode('ascii')}
                          for m in re.finditer(rb'[ -~]{5,}', data)
                          if re.search(rb'leaf|leaves|texture|mediat|meditat|time|speed|\.dds|\.p[a-z]+$', m.group(), re.I)]
        records.append(row)
(OUT / 'asset-evidence.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf8')
for row in records:
    print(row['path'])
    for item in row['strings']:
        if row['group'] in ('0007','0000') or re.search('mediat|meditat', item['text'], re.I):
            print(item)
