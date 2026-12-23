"""Read the context argument actually captured at native descriptor application."""
import json,struct
from pathlib import Path
from probe_running_game import Reader,find_game
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
game=find_game()
if not game:raise ValueError('Game unavailable')
sources=list(OUT.glob(f'native-probe-v2-{game[0]}-*.jsonl'))
if len(sources)!=1:raise ValueError('Expected current-process diagnostic log')
rows=[]
for line in sources[0].read_text().splitlines():
    try:row=json.loads(line)
    except json.JSONDecodeError:continue
    if row.get('kind')==1:rows.append(row)
result={'pid':game[0],'contexts':[]};seen=set()
for row in reversed(rows):
    args=struct.unpack_from('<4Q',bytes.fromhex(row['task']))
    context=args[2]
    if context in seen:continue
    seen.add(context);r=Reader(*game[:3])
    try:
        kind=r.rtti(context)
        vtable=r.ptr(context)
        result['contexts'].append({'sample':row['sample'],'address':hex(context),'type':kind,
                                   'slot88_rva':hex(r.ptr(vtable+0x88)-game[1]),
                                   'raw':r.read(context,128).hex()})
    except (OSError,ValueError,UnicodeError) as exc:
        result['contexts'].append({'sample':row['sample'],'address':hex(context),'error':str(exc)})
    finally:r.close()
    if len(seen)>=6:break
(OUT/f'spawn-context-argument-{game[0]}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
