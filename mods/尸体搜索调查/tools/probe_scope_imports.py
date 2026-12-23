"""Read-only bounded imported action chart survey; no game input required."""
import sys,json,struct
from pathlib import Path
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path[:0]=[str(ROOT/'mods/冥想功能/tools'),str(ROOT/'mods/取消收武器警惕状态/tools')]
from probe_running_game import Reader,find_game
from capture_revival_state import frame
game=find_game()
if not game:raise RuntimeError('Game not running')
r=Reader(*game[:3])
try:
 f=frame(r,game[1],0x6d69190);parent=int(f['channels'][0]['node_pointer'],16)
 def describe(p):
  name=r.read(r.ptr(r.ptr(p+0x18)),128).split(b'\0')[0].decode()
  words=r.ptr(p+0x110);size=struct.unpack('<I',r.read(p+0x118,4))[0]
  return {'address':hex(p),'name':name,'size':size,'indices':struct.unpack('<I',r.read(p+0x120,4))[0],
   'tail':r.read(words+size-48,48).hex() if 48<=size<=100000 else None}
 count=r.read(parent+0x2a3,1)[0];children=r.ptr(parent+0x218)
 result={'pid':game[0],'parent':describe(parent),'count':count,'children':[describe(r.ptr(children+i*8)) for i in range(count)],'read_only':True}
 out=MOD/'research/failure-0.2.0/IMPORTS.json';out.write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps(result,indent=2))
finally:r.close()
