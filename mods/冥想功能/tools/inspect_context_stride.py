"""Find fixed-stride resource runs anchored by exact runtime byte matches."""
import json
import struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
items=json.loads((ROOT/'research/context_resource_matches.json').read_text(encoding='utf-8'))
report=[]
for file in sorted({m['file'] for row in items for m in row['matches']}):
    data=(ROOT/file).read_bytes()
    offsets=sorted({int(m['offset'],16) for row in items for m in row['matches'] if m['file']==file})
    first=offsets[0];last=offsets[-1];stride=276
    # Anchored fixed prefix is evidence, not a full parser.
    prefix=data[first:first+8]
    while first>=stride and data[first-stride:first-stride+8]==prefix:first-=stride
    while last+stride+8<=len(data) and data[last+stride:last+stride+8]==prefix:last+=stride
    report.append({'file':file,'stride_hypothesis':stride,'first_prefix_run':hex(first),'last_prefix_run':hex(last),
        'prefix_run_count':(last-first)//stride+1,'prefix':prefix.hex(),
        'before_first_hex':data[max(0,first-64):first].hex(),
        'observed_indices_relative_to_prefix_run':[(hex(at),(at-first)//stride) for at in offsets],
        'all_intermediate_prefixes_match':all(data[at:at+8]==prefix for at in range(first,last+1,stride)),
        'header_word':struct.unpack_from('<I',data)[0]})
(ROOT/'research/context_stride.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
