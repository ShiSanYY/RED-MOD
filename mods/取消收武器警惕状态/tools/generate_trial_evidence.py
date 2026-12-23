"""Generate exact byte guards from decoded, project-local evidence."""
import json
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
e=json.loads((ROOT/'research/decoded_graph_conditions.json').read_text())
c=e['charts'][0]; b=(ROOT/c['source']).read_bytes()
pe=pefile.PE(str(ROOT.parent/'冥想功能/research/binary_copy/CrimsonDesert.exe'),fast_load=True)
lines=['#pragma once','#include <cstdint>','namespace alert {',
       'inline constexpr unsigned char entry_code[]={'+','.join(hex(v) for v in pe.get_data(0x2372df6,32))+'};',
       'struct Guard {unsigned index; unsigned offset; unsigned size; unsigned char bytes[32];};']
for ref,name in [(191,'enter'),(485,'leave')]:
    link=next(r for g in c['graphs'] for r in g['records'] if r.get('reference')==ref and 'conditions' in r)
    cond=link['conditions'];lines.append(f'inline constexpr Guard {name}_guards[]={{')
    for t in cond['tokens']:
        n=4+len(bytes.fromhex(t['payload_hex']));off=t['file_offset'];assert n<=32
        lines.append('{'+f'{t["index"]},{off-c["layout"]["words"]},{n},'+'{'+','.join(hex(v) for v in b[off:off+n])+'}},')
    lines.append('};')
lines.append('}')
(ROOT/'src/trial_evidence.hpp').write_text('\n'.join(lines)+'\n')
print('Generated two exact expression guards')
