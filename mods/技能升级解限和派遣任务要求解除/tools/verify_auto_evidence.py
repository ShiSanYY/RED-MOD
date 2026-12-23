"""Validate the target set against retained read-only snapshots; never claim fresh live coverage."""
from pathlib import Path
import json,struct,hashlib
root=Path(__file__).resolve().parents[1];p=root/'research/element-fix'
targets=json.loads((p/'auto-targets.json').read_text())
live=json.loads((p/'auto-live-preflight.json').read_text())
elements=json.loads((p/'live-elements.json').read_text())
assert live['targets_verified'] in (162,174)
entries={e['row']:e for e in elements['knowledge']}
for sr,sk,kr,kk,cap,reason,parent in targets[162:]:
 e=entries[kr];assert e['key']==kk and len(e['levels'])==cap==1
 assert reason==0x14 and parent<162
 assert any(bytes.fromhex(a['raw'])[0x44]==5 for a in e['levels'][0]['learn'])
assert len(targets)==174
out={'status':'PASS','targets':174,'live_main_targets':live['targets_verified'],
 'live_main_pid':live['pid'],'retained_element_pid':elements['pid'],
 'fresh_combined_live_check':live['targets_verified']==174,
 'limitation':'Game not running for final combined recheck. Main native preflight and retained branch snapshots are separate observations; gameplay unverified.',
 'evidence_sha256':{n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in ['auto-live-preflight.json','live-elements.json','auto-targets.json']}}
(p/'auto-evidence.json').write_text(json.dumps(out,indent=2))
print('PASS: 174 targets against retained evidence; no fresh combined live check or gameplay claim')
