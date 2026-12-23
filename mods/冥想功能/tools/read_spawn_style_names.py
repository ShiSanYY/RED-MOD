"""Read initialized SpawnStyle enum cache populated by native 1953bd0."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
r=Reader(*game[:3]);result={'pid':game[0],'styles':[]}
try:
    names=r.ptr(game[1]+0x6ddc898)
    count=struct.unpack('<I',r.read(game[1]+0x6ddc8a0,4))[0]
    values=r.ptr(game[1]+0x6ddc8a8)
    if not 0<count<=128:raise ValueError('Enum cache unavailable or invalid')
    for i in range(count):
        value=struct.unpack('<I',r.read(values+i*4,4))[0]
        text=r.read(r.ptr(r.ptr(names+i*8)),128).split(b'\0',1)[0].decode('ascii')
        if not text or not all(32<=ord(c)<127 for c in text):raise ValueError('Invalid enum name')
        result['styles'].append({'value':value,'name':text})
finally:r.close()
(OUT/f'spawn-style-names-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
