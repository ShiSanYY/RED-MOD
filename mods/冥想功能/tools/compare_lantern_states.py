"""Compare saved VM_READ-only lantern observations; no game access."""
import argparse,json
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('before',type=Path)
parser.add_argument('after',type=Path)
args=parser.parse_args()
def read(path):
    d=json.loads(path.read_text(encoding='utf-8-sig'))
    if 'output' in d:d=json.loads(Path(d['output']).read_text(encoding='utf-8'))
    return d
before,after=read(args.before),read(args.after)
if before['pid']!=after['pid'] or before['actor']!=after['actor']:raise ValueError('Different process or actor')
def entries(d):
    return {c['address']:(s,c) for s in d['scenes'] for c in s['components'] if 'effect_name' in c and s['lantern_descendant']}
a,b=entries(before),entries(after)
def changed(x,y):
    if not x or not y:return None
    x,y=bytes.fromhex(x),bytes.fromhex(y)
    return [{'offset':hex(i),'before':x[i:i+8].hex(),'after':y[i:i+8].hex()}
            for i in range(0,min(len(x),len(y)),8) if x[i:i+8]!=y[i:i+8]]
out={'pid':before['pid'],'removed':[a[k][1]['effect_name'] for k in a.keys()-b.keys()],
     'added':[{'name':b[k][1]['effect_name'],'parameters':b[k][1]['parameters']} for k in b.keys()-a.keys()],
     'retained':[{'name':b[k][1]['effect_name'],'effect_changes':changed(a[k][1].get('effect_state'),b[k][1].get('effect_state')),
                  'scene_changes':changed(a[k][0].get('scene_state'),b[k][0].get('scene_state')),
                  'runtime_changes':changed(a[k][1].get('runtime_state'),b[k][1].get('runtime_state'))} for k in a.keys()&b.keys()]}
print(json.dumps(out,indent=2))
