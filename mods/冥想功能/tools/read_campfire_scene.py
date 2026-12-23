"""Bounded read-only survey of the positively matched native campfire scene."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
matches=json.loads((OUT/'matched-campfires.json').read_text())
rows=[x for x in matches if x['pid']==game[0] and x['names'][0]=='gimmick_craft_cook_campfire_05']
if len(rows)!=1:raise ValueError('Expected one confirmed campfire')
r=Reader(*game[:3]);result={'pid':game[0],'source':rows[0],'arrays':[]}
try:
    component=int(rows[0]['component'],16)
    if r.rtti(component)['type']!='.?AVClientGimmickActorComponent@pa@@':raise ValueError('Component changed')
    if struct.unpack('<H',r.read(component+0x48,2))[0]!=12793:raise ValueError('Chart changed')
    weak=r.ptr(component+0x18);kind=r.rtti(weak)
    root=weak-kind['subobject_offset'];result.update(scene=hex(root),type=r.rtti(root))
    data=r.read(root,512)+r.read(root+512,128);result['scene_bytes']=data.hex()
    for offset in range(0,624,8):
        ptr,count,cap=struct.unpack_from('<QII',data,offset)
        if not 0<count<=cap<=64 or ptr<0x10000:continue
        try:
            contents=r.read(ptr,min(count*8,512));objects=[]
            for i in range(count):
                obj=struct.unpack_from('<Q',contents,i*8)[0]
                try:
                    kind=r.rtti(obj);objects.append({'index':i,'object':hex(obj),**kind})
                except (OSError,ValueError,UnicodeError):pass
            if objects:result['arrays'].append({'offset':hex(offset),'count':count,'objects':objects})
        except (OSError,ValueError):pass
    result['stable']=r.ptr(component+0x18)==weak
finally:r.close()
(OUT/f'campfire-scene-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k!='scene_bytes'}))
