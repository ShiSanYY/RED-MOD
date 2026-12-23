"""Read-only validation of native request entry, frame site and actor data."""
from live_survey import ROOT,SurveyReader,find_game
import hashlib,json,struct
from pathlib import Path
g=find_game();assert g
assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()==json.loads((ROOT/'research/host.json').read_text())['sha256']
r=SurveyReader(*g[:3]);out={'read_only':True,'pid':g[0]}
try:
 assert r.read(g[1]+0xa55ebc,8).hex()=='498b7f284883c708'
 assert r.read(g[1]+0xb92930,5).hex()=='48895c2408'
 world=r.ptr(g[1]+0x6c2d9f0);manager=r.ptr(world+0x30);user=r.ptr(manager+0x58);actor=r.ptr(user+0xd8)
 kn=r.ptr(r.ptr(actor+0x68)+0x150);assert r.ptr(kn)==g[1]+0x54af200;assert r.ptr(kn+8)==actor
 network=r.ptr(g[1]+0x6c2d9d0);out['native_sender_ready']=r.read(network+0x112,1)[0]
 out['component']=r.rtti(kn);data=r.ptr(kn+0x18)
 kt=r.ptr(r.ptr(g[1]+0x6c2e2d8)+0x58);st=r.ptr(r.ptr(g[1]+0x6c2e330)+0x58)
 targets=json.loads((ROOT/'research/element-fix/auto-targets.json').read_text());remaining=0
 for sr,sk,kr,kk,cap,reason,parent in targets:
  sp=r.ptr(st+sr*8);kp=r.ptr(kt+kr*8)
  assert struct.unpack('<I',r.read(sp,4))[0]==sk
  assert struct.unpack('<H',r.read(sp+0xa0,2))[0]==kr
  assert struct.unpack('<I',r.read(kp,4))[0]==kk
  assert struct.unpack('<I',r.read(kp+0x90,4))[0]==cap
  current=struct.unpack('<I',r.read(data+kr*24,4))[0];assert current<=cap
  remaining+=cap-current
 out.update(targets_verified=len(targets),remaining_level_requests=remaining,status='PASS: frame bytes, sender bytes, component owner, all identities/caps; no calls or writes')
finally:r.close()
(ROOT/'research/element-fix/auto-live-preflight.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
