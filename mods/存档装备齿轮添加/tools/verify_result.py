"""Read-only verification after re-equipping; does not save or reload the game."""
import argparse,json,struct
from capture_targets import capture,ROOT
from gear_plan import REQUESTS
ap=argparse.ArgumentParser();ap.add_argument('--transaction',type=str);a=ap.parse_args()
p=ROOT/'research'/a.transaction if a.transaction else max((ROOT/'research').glob('transaction-*.json'),key=lambda p:p.stat().st_mtime_ns)
j=json.loads(p.read_text('utf8'))
if j['status']!='both_realms_verified_idempotent':raise RuntimeError('No completed transaction')
before=j['snapshot'];selection={i['instance']:i for i in before['client']['items']}
now=capture(selection)
if now['pid']!=before['pid'] or now['differences']:raise RuntimeError('Session changed or realm mismatch')
for realm in ('client','server'):
 for item in now[realm]['items']:
  old=next(i for i in before[realm]['items'] if i['tag']==item['tag'])
  expected=next(i for i in j['after'][realm]['items'] if i['tag']==item['tag'])
  raw=bytes.fromhex(item['raw']);prior=bytes.fromhex(old['raw'])
  if item['unlocked']!=expected['unlocked']:raise RuntimeError('Unlocked count differs from transaction result')
  for start,n in [(0,12),(16,8),(0x40,2)]:
   if raw[start:start+n]!=prior[start:start+n]:raise RuntimeError('Identity/refinement/quantity/durability changed')
  sockets=bytes.fromhex(item['sockets']);wanted=bytes.fromhex(expected['sockets'])
  for index in range(5):
   if sockets[index*6:index*6+5]!=wanted[index*6:index*6+5]:raise RuntimeError('Socket content changed')
  for gear in REQUESTS[item['tag']]:
   if not any(struct.unpack_from('<H',sockets,k*6)[0]==gear for k in range(item['unlocked'])):raise RuntimeError('Missing gear')
result=dict(transaction=str(p),pid=now['pid'],both_realms_verified=True,all_equipped=all(i['location']=='equipped' for i in now['client']['items']),save_reload_verified=False,gameplay_effects_verified=False)
(ROOT/'research/VERIFICATION.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
