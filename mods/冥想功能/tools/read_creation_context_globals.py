"""Read the small global chains referenced by native 26ce810; no writes/calls."""
import json
from pathlib import Path
from probe_running_game import Reader,find_game
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
r=Reader(*game[:3]);result={'pid':game[0],'nodes':[]}
def record(label,address):
    item={'label':label,'address':hex(address)}
    try:item.update(r.rtti(address))
    except (OSError,ValueError,UnicodeError):item['type']=None
    result['nodes'].append(item)
try:
    for rva in (0x6c2dd58,0x6c2dd60,0x6c2dd88,0x6c2dd90):
        try:
            first=r.ptr(game[1]+rva);record(f'global-{rva:x}',first)
            for offset in (8,0x30):
                try:record(f'global-{rva:x}/{offset:x}',r.ptr(first+offset))
                except (OSError,ValueError):pass
            if rva in (0x6c2dd58,0x6c2dd60):
                manager=r.ptr(first+8)
                for offset in (0x50,0x58,0x60):
                    try:record(f'global-{rva:x}/8/{offset:x}',r.ptr(manager+offset))
                    except (OSError,ValueError):pass
            second=r.ptr(first);record(f'global-{rva:x}/0',second)
            third=r.ptr(second+8);record(f'global-{rva:x}/0/8',third)
            for offset in (0x28,0x210):
                try:record(f'global-{rva:x}/0/8/{offset:x}',r.ptr(third+offset))
                except (OSError,ValueError):pass
        except (OSError,ValueError):pass
finally:r.close()
(OUT/f'creation-context-globals-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
