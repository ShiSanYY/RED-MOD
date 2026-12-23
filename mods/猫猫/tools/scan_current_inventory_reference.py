"""Read-only comparison of the maintained Trinity reference and build 2850."""
import json
import re
from pathlib import Path
import pefile
from verify_inventory_signatures import EXE, EXPECTED, compile_signature
import hashlib

root = Path(__file__).resolve().parents[1]
source = (root / 'research/trinity-current/offsets.h').read_text(encoding='utf-8-sig')
patterns = {}
for m in re.finditer(r'inline constexpr const char\* (kSig_(?:Inv|TrItemValue)\w+)\s*=\s*((?:"[^"]*"\s*)+);', source):
    value = ''.join(re.findall(r'"([^"]*)"', m[2]))
    if value and re.fullmatch(r'[0-9A-Fa-f?\s]+', value):
        patterns[m[1]] = value
# Preserve all candidates; no first-hit selection or runtime use.
patterns['holder_insert_shape'] = '48 89 5C 24 ? 4C 89 44 24 ? 48 89 54 24 ? 48 89 4C 24 ? 55 56 57 41 54 41 55 41 56 41 57'
patterns['placement_shape'] = '48 89 5C 24 ? 4C 89 44 24 ? 55 56 57 48 83 EC ?'
data = EXE.read_bytes()
assert hashlib.sha256(data).hexdigest() == EXPECTED
pe = pefile.PE(data=data, fast_load=True)
sections = [(s.VirtualAddress, s.get_data()) for s in pe.sections if s.Characteristics & 0x20000000]
result = {}
for name, pattern in patterns.items():
    regex = compile_signature(pattern)
    hits = [hex(base + m.start()) for base, raw in sections for m in regex.finditer(raw)]
    result[name] = {'pattern': pattern, 'matches': hits}
(root / 'research/trinity-current/SIGNATURES-2850.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
for name, row in result.items():
    print(name, row['matches'][:30], 'total', len(row['matches']))
