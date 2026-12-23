import sys,json,struct,re
from pathlib import Path
from capture_hand_scenes import ROOT,find_game,Reader,capture

def graph(g,c):
 r=Reader(*g[:3]);nodes=[];seen=set();q=[(c,0,'component')]
 try:
  while q and len(seen)<100:
   p,depth,trail=q.pop(0)
   if p in seen:continue
   seen.add(p)
   try:b=r.read(p,256)
   except (OSError,ValueError):continue
   strings=[m.group().decode('ascii') for m in re.finditer(rb'[a-zA-Z_][a-zA-Z0-9_./-]{7,}',b)]
   nodes.append(dict(address=hex(p),trail=trail,raw=b.hex(),strings=strings))
   for off in ([0xa8,0xb0,0xd8,0xe8] if depth==0 else range(0,80,8)):
    value=struct.unpack_from('<Q',b,off)[0]
    if depth<4 and 0x200000000<value<0x800000000000 and value%8==0:q.append((value,depth+1,trail+'+'+hex(off)))
 finally:r.close()
 return nodes
if __name__=='__main__':
 g=find_game();d=capture(g);c=next(c for s in d['scenes'] for c in s['components'] if c['vtable']=='0x5a33e40')
 nodes=graph(g,int(c['address'],16));out=ROOT/'research/hand-scenes/mesh-resource-layout.json';out.write_text(json.dumps(nodes,indent=2))
 print([(n['trail'],n['strings']) for n in nodes if n['strings']])
