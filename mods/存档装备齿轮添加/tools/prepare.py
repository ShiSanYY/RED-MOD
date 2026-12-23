"""Select currently worn items afresh for each save/session; no game writes."""
import json
from capture_targets import capture,ROOT
s=capture()
if s['differences']:raise RuntimeError('Client/server mismatch; no selection created')
p=ROOT/'research/SELECTION.json'
p.write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf8')
print('Selected current equipment. Open necessary slots at the witch, then unequip all three into the carried bag.')
print(p)
