"""Read-only triangle separation check for the saved meditation selection."""
from pathlib import Path
import json
import numpy as np
R=Path(__file__).resolve().parents[2]
M=R/'mods/冥想功能'; O=M/'research/placement-1.7.14'
c=json.loads((O/'scene.json').read_text('utf8'));s=json.loads((O/'selection.json').read_text('utf8'))
triangles=[]
for role in ['primary','secondary']:
    d=next(m for m in c['models'] if m['role']==role)
    raw=(M/'preview-calibrated/assets'/d['geometry']['file']).read_bytes()
    mat=np.array(s['matrices'][role]).reshape(4,4).T;parts=[]
    for p in d['geometry']['parts']:
        v=np.frombuffer(raw,dtype='<f4',offset=p['offset'],count=p['vertices']*3).reshape(-1,3)
        idx=np.frombuffer(raw,dtype='<u4',offset=p['offset']+p['vertices']*24,count=p['indices']).reshape(-1,3)
        parts.append((v@mat[:3,:3].T+mat[:3,3])[idx])
    triangles.append(np.concatenate(parts))
def tree(t,ids):
    a=t[ids];lo=a.min(axis=(0,1));hi=a.max(axis=(0,1))
    if len(ids)<=12:return lo,hi,ids,None
    k=np.argmax(hi-lo);order=ids[np.argsort(a.mean(axis=1)[:,k])];n=len(order)//2
    return lo,hi,None,(tree(t,order[:n]),tree(t,order[n:]))
a,b=triangles;roots=[tree(t,np.arange(len(t))) for t in triangles]
pairs=[]
def traverse(x,y):
    if np.any(x[1]<y[0]-1e-8) or np.any(y[1]<x[0]-1e-8):return
    if x[3] is not None:
        for child in x[3]:traverse(child,y)
    elif y[3] is not None:
        for child in y[3]:traverse(x,child)
    else:
        aa=a[x[2]];bb=b[y[2]]
        mask=np.all(aa.max(1)[:,None,:]>=bb.min(1)[None,:,:]-1e-8,axis=2)&np.all(bb.max(1)[None,:,:]>=aa.min(1)[:,None,:]-1e-8,axis=2)
        ii,jj=np.where(mask);pairs.extend(zip(x[2][ii],y[2][jj]))
traverse(*roots)
hits=[]
for i,j in pairs:
    ta,tb=a[i],b[j];ea=np.roll(ta,-1,axis=0)-ta;eb=np.roll(tb,-1,axis=0)-tb
    na=np.cross(ea[0],ea[1]);nb=np.cross(eb[0],eb[1])
    if min(np.linalg.norm(na),np.linalg.norm(nb))<1e-12:continue
    axes=[na,nb,*[np.cross(x,y) for x in ea for y in eb],*[np.cross(na,x) for x in ea],*[np.cross(nb,x) for x in eb]]
    separated=False
    for axis in axes:
        norm=np.linalg.norm(axis)
        if norm<1e-12:continue
        pa=ta@(axis/norm);pb=tb@(axis/norm)
        if pa.max()<pb.min()-1e-7 or pb.max()<pa.min()-1e-7:separated=True;break
    if not separated:hits.append([int(i),int(j)])
report={'triangles':[len(a),len(b)],'broadphase_pairs':len(pairs),'surface_intersection_pairs':len(hits),'examples':hits[:20],
        'scope':'Saved preview meshes only; 1e-7 metre contact tolerance, degenerate triangles excluded; no full containment test or other equipment coverage.'}
(O/'MESH-SEPARATION.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(report)
