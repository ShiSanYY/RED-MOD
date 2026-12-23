"""Recheck previously observed target addresses, read-only; reject changed identities."""
from pathlib import Path
import sys,json,struct,time
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MOD.parents[1]/'mods/冥想功能/tools'))
from probe_running_game import Reader,find_game
source=Path(sys.argv[1]);saved=json.loads(source.read_text())
game=find_game()
assert game and game[0]==saved['pid']
seed=saved['samples'][0];target=seed['matches'][0]
r=Reader(*game[:3]);samples=[]
try:
 for i in range(3):
  actor=int(seed['actor'],16);catch=int(seed['catch'],16);p=int(target['actor'],16)
  entity=struct.unpack('<I',r.read(p+0x60,4))[0]
  held=struct.unpack('<I',r.read(catch+0x38,4))[0]
  assert entity==held==target['entity_id']
  assert r.ptr(r.ptr(actor+0x68)+0x70)==catch and r.ptr(catch+8)==actor
  loot=r.ptr(r.ptr(p+0x68)+0xc8);assert r.ptr(loot+8)==p
  block=r.read(loot,0x80);cached=block[0x6c]
  lists=[];eligible=[]
  for off,width in ((0x58,64),(0x48,24)):
   address,n=struct.unpack_from('<QI',block,off);assert n<=256
   raw=b''.join(r.read(address+j*width,width) for j in range(n))
   for j in range(n):
    entry=raw[j*width:(j+1)*width];mask=struct.unpack_from('<I',entry)[0]
    available=entry[8]==0 if width==64 else struct.unpack_from('<q',entry,16)[0]>0
    if mask&1 and available:eligible.append({'list':hex(off),'index':j})
   lists.append({'offset':hex(off),'stride':width,'count':n,'raw':raw.hex()})
  assert r.read(loot,0x80)==block and struct.unpack('<I',r.read(catch+0x38,4))[0]==held
  samples.append({'target':hex(p),'entity':entity,'loot':hex(loot),'rtti':r.rtti(loot),'cached':cached,'native_mode0_has_loot':bool(eligible) if cached else None,'eligible':eligible,'lists':lists})
  time.sleep(.15)
finally:r.close()
out=MOD/'research'/('corpse-recheck-'+time.strftime('%Y%m%d-%H%M%S')+'.json')
out.write_text(json.dumps({'pid':game[0],'source':str(source),'native_rule':'e4a7ee0 cached, mode0, empty filter; no game function called','samples':samples},indent=2),encoding='utf8')
print(json.dumps({'path':str(out),'samples':[{k:v for k,v in s.items() if k!='lists'} for s in samples]}))
