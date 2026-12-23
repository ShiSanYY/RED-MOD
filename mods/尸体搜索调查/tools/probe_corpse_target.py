"""Read-only held-corpse association and native loot-cache snapshot; no game calls."""
from pathlib import Path
import sys,json,struct,time,hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'mods/冥想功能/tools'))
from probe_running_game import Reader,find_game
from capture_revival_state import frame
game=find_game()
if not game:raise ValueError('No game')
if hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7':raise ValueError('Wrong game')
results=[]
for sample in range(2):
 r=Reader(*game[:3]);row={'sample':sample}
 try:
  f=frame(r,game[1],0x6d69190);actor=int(f['actor'],16);table=r.ptr(actor+0x68);catch=r.ptr(table+0x70);interaction=r.ptr(table+0x98)
  raw=r.read(catch,0x70);ids=struct.unpack_from('<I',raw,0x28)[0],struct.unpack_from('<I',raw,0x38)[0]
  row.update({'actor':hex(actor),'player_entity_id':struct.unpack('<I',r.read(actor+0x60,4))[0],'chart':f['channels'][0]['chart'],'catch':hex(catch),'catch_rtti':r.rtti(catch),
    'catch_raw':raw.hex(),'catch_id28':ids[0],'catch_id38':ids[1],'interaction_raw':r.read(interaction,512).hex()})
  world=r.ptr(game[1]+0x6d69190);manager=r.ptr(world+0x30);array=r.ptr(manager+0x128);count,capacity=struct.unpack('<II',r.read(manager+0x130,8))
  if not 0<=count<=capacity<=4096 or r.ptr(array)!=actor:raise ValueError('Unverified population descriptor')
  entries=[]
  for start in range(0,count,64):entries.extend(struct.unpack('<'+'Q'*min(64,count-start),r.read(array+start*8,min(64,count-start)*8)))
  row['population_count']=count;row['matches']=[]
  for p in dict.fromkeys(v for v in entries if v>=0x10000):
   try:
    identity=r.read(p+0x58,16);entity=struct.unpack_from('<I',identity,8)[0]
    if not entity or entity not in ids:continue
    item={'actor':hex(p),'entity_id':entity,'identity_raw':identity.hex(),'type':r.rtti(p),'owner_id_ac':struct.unpack('<I',r.read(p+0xac,4))[0]}
    ct=r.ptr(p+0x68);loot=r.ptr(ct+0xc8);item['loot']=hex(loot)
    if loot:
     item['loot_rtti']=r.rtti(loot);block=r.read(loot,0x80);item['loot_raw']=block.hex()
     item['cached']=block[0x6c];item['lists']=[]
     for off,width in ((0x58,64),(0x48,24)):
      address,n=struct.unpack_from('<QI',block,off)
      if n>256:raise ValueError('Loot count exceeds snapshot bound')
      data=b''.join(r.read(address+i,min(512,n*width-i)) for i in range(0,n*width,512)) if n else b''
      item['lists'].append({'offset':hex(off),'address':hex(address),'count':n,'stride':width,'raw':data.hex()})
     item['loot_stable']=r.read(loot,0x80)==block
    row['matches'].append(item)
   except (OSError,ValueError) as e:
    errors=row.setdefault('entry_errors',{});errors[str(e)]=errors.get(str(e),0)+1
  row['stable']=r.read(catch,0x70)==raw and r.ptr(table+0x70)==catch and r.ptr(manager+0x128)==array
 except (OSError,ValueError,UnicodeError) as e:row['error']=str(e)
 finally:r.close()
 results.append(row);time.sleep(.2)
path=MOD/'research'/('corpse-target-'+time.strftime('%Y%m%d-%H%M%S')+'.json')
path.write_text(json.dumps({'pid':game[0],'scope':__doc__,'samples':results},indent=2),encoding='utf8')
print(json.dumps({'path':str(path),'samples':[{k:v for k,v in x.items() if k not in ('catch_raw','interaction_raw')} for x in results]}))
