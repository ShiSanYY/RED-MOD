"""Read initialized FieldGimmickSaveData reflection metadata, without native calls."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
r=Reader(*game[:3])
try:
    meta=game[1]+0x6c57120
    kind=r.rtti(meta)
    if 'FieldGimmickSaveData' not in kind['type']:raise ValueError('Wrong metadata type')
    props=r.ptr(meta+0x38);count=struct.unpack('<I',r.read(meta+0x40,4))[0]
    if not 0<count<=128:raise ValueError('Invalid property count')
    pointers=[r.ptr(props+i*8) for i in range(count)]
finally:r.close()
result={'pid':game[0],'metadata':hex(meta),'type':kind,'count':count,'properties':[]}
for prop in pointers:
    r=Reader(*game[:3])
    try:
        raw=r.read(prop,128)
        item={'address':hex(prop),'type':r.rtti(prop),'raw':raw.hex(),'strings':[]}
        for offset in range(8,128,8):
            ptr=struct.unpack_from('<Q',raw,offset)[0]
            for indirect in (False,True):
                try:
                    target=r.ptr(ptr) if indirect else ptr
                    text=r.read(target,128).split(b'\0',1)[0]
                    if 3<=len(text)<128 and all(32<=c<127 for c in text):
                        item['strings'].append({'offset':hex(offset),'indirect':indirect,'text':text.decode('ascii')})
                except (OSError,ValueError):pass
        result['properties'].append(item)
    except (OSError,ValueError,UnicodeError) as exc:
        result['properties'].append({'address':hex(prop),'error':str(exc)})
    finally:r.close()
(OUT/f'field-gimmick-metadata-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({'type':kind,'count':count,'properties':[{'type':p.get('type'),'strings':p.get('strings')} for p in result['properties']]}))
