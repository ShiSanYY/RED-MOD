"""120-second read-only synchronized capture; no injection, input or game writes."""
from probe_mount import *
from playback_clock_2850 import observe_clock
from capture_revival_state import frame
sys.path.insert(0,str(ROOT/'mods/火枪免装弹/tools'))
from capture_firearm import inspect_slot_layout
import argparse

def main():
 p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,default=120);a=p.parse_args()
 assert 0<a.seconds<=180
 g=find_game()
 if not g:raise RuntimeError('game not running')
 folder=MOD/'research/fade-blend-0.2.7/capture';folder.mkdir(parents=True,exist_ok=True)
 path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.jsonl')
 start=time.monotonic();count=errors=0;names=set()
 with path.open('x',encoding='utf8') as f:
  f.write(json.dumps({'header':True,'pid':g[0],'base':hex(g[1]),'read_only':True,'seconds':a.seconds,'target_hz':30})+'\n');f.flush()
  print('CAPTURE_STARTED '+str(path),flush=True)
  while time.monotonic()-start<a.seconds:
   row={'t':time.monotonic()-start,'utc':datetime.now(timezone.utc).isoformat()}
   try:
    r=Reader(*g[:3])
    try:
     row['chart']=frame(r,g[1],0x6c2d9f0);row['layout']=inspect_slot_layout(r,row['chart'])
     row['equipment']=capture(r,count==0)
     row['playback']=observe_clock(g,0x6c2d9f0)
     for ch in row['playback'].get('channels',[]):
      for node in ch.get('query_chain',[]):
       addr=int(node['address'],16);node['raw_200']=r.read(addr,0x200).hex()
       name=node.get('embedded_request',{}).get('resource_name',{}).get('text')
       if name:names.add(name)
       # Retain adjacent blend children only when they share a known query ABI.
       children=[]
       if node.get('query_rva')=='0x2d94fc0':
        for offset in range(0x80,0xd0,8):
         try:
          child=r.ptr(addr+offset);vt=r.ptr(child);query=r.ptr(vt+0x38)-g[1]
          if query in (0x2d94fc0,0x2d9ad90):children.append({'offset':hex(offset),'address':hex(child),'query_rva':hex(query),'raw_200':r.read(child,0x200).hex()})
         except (OSError,ValueError):pass
       node['adjacent_children']=children
     control=int(row['equipment']['control'],16);ik=r.ptr(control+0x108)
     row['limb_ik_count']=int.from_bytes(r.read(ik+0xc8,4),'little')
    finally:r.close()
   except (OSError,ValueError,UnicodeError,KeyError) as e:row['error']=str(e);errors+=1
   f.write(json.dumps(row)+'\n');f.flush();count+=1
   if count%300==0:print(json.dumps({'samples':count,'errors':errors,'elapsed':round(time.monotonic()-start)}),flush=True)
   time.sleep(max(0,start+count/30-time.monotonic()))
 summary={'path':str(path),'samples':count,'errors':errors,'animations':sorted(names),'seconds':time.monotonic()-start,'read_only':True}
 path.with_suffix('.summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
