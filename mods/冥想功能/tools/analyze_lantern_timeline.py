"""Summarize changes in saved lantern components, with no process access."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('timeline',type=Path);a=p.parse_args()
objects={}
for line in a.timeline.read_text().splitlines():
    row=json.loads(line)
    if 'snapshot' not in row:continue
    data=json.loads(Path(row['snapshot']).read_text())
    for scene in data['scenes']:
        if not scene['lantern_descendant']:continue
        for c in scene['components']:
            if 'effect_name' not in c:continue
            obj=objects.setdefault(c['address'],{'name':c['effect_name'],'first':row['t'],'last':row['t'],'samples':0,'fields':{}})
            obj['last']=row['t'];obj['samples']+=1
            for kind,raw in [('component',c['effect_state']),('scene',scene['scene_state'])]:
                raw=bytes.fromhex(raw)
                for offset in range(len(raw)):
                    if kind=='scene' and 0x88<=offset<0xe0:continue # moving bounds/orientation
                    field=obj['fields'].setdefault(f'{kind}+{offset:x}',{})
                    field.setdefault(str(raw[offset]),[]).append(row['t'])
for obj in objects.values():
    obj['fields']={k:{value:[min(times),max(times),len(times)] for value,times in values.items()}
                   for k,values in obj['fields'].items() if len(values)>1}
print(json.dumps(objects,indent=2))
