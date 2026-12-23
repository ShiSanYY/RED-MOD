from pathlib import Path
import json,struct
m=Path('mods/马上武器安放');out={}
for p in (m/'research/extracted').rglob('ride*.paac'):
 d=p.read_bytes();pos=4;actions=[]
 for i in range(struct.unpack_from('<I',d)[0]):
  start=pos;h=d[pos:pos+156];assert len(h)==156;pos+=156
  size=0
  for off,w in zip(range(104,144,4),[12,16,104,148,24,36,12,96,12,12]):
   begin,n,flags=struct.unpack_from('<HBB',h,off);assert begin==size;size+=n*w
  assert struct.unpack_from('<I',h,140)[0]==size;pos+=size
  for width in [1,2]:n=struct.unpack_from('<I',d,pos)[0];pos+=4+n*width
  n=d[pos];pos+=1;events=[struct.unpack_from('<ffIII',d,pos+j*20) for j in range(n)];pos+=n*20
  assert d[pos]==0;pos+=1
  actions.append({'index':i,'offset':hex(start),'duration':struct.unpack_from('<f',h,4)[0],'clip':struct.unpack_from('<H',h,144)[0],'events':events})
 out[p.stem]=actions
 print(p.stem,[(x['index'],x['duration'],x['clip']) for x in actions if x['clip'] in ({'ride_upper':{29,31},'ride_weapon_upper':{13},'ride_weapon_twohandsword_upper':{2}}.get(p.stem,set()))])
(m/'research/draw-stow-left/ACTION-HEADERS.json').write_text(json.dumps(out,indent=2))
