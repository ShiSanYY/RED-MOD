"""Ninety-second VM_READ-only synchronized weapon/action capture; no game input or writes."""
from probe_mount import *
from playback_clock_2850 import observe_clock
from capture_revival_state import frame
sys.path.insert(0,str(ROOT/'mods/火枪免装弹/tools'))
from capture_firearm import inspect_slot_layout

def main():
 g=find_game()
 if not g:raise RuntimeError('game not running')
 folder=MOD/'research/bone-follow-0.2.4/capture';folder.mkdir(parents=True,exist_ok=True)
 path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.jsonl')
 start=time.monotonic();errors=0;count=0;names=set();last=None
 with path.open('x',encoding='utf8') as f:
  f.write(json.dumps({'header':True,'pid':g[0],'base':hex(g[1]),'read_only':True,'seconds':90,'target_hz':20})+'\n');f.flush()
  print('CAPTURE_STARTED '+str(path),flush=True)
  while time.monotonic()-start<90:
   row={'t':time.monotonic()-start,'utc':datetime.now(timezone.utc).isoformat()}
   try:
    r=Reader(*g[:3])
    try:
     row['chart']=frame(r,g[1],0x6c2d9f0)
     signature=[(x['channel'],x.get('chart'),x.get('state')) for x in row['chart']['channels']]
     # Keep slot/config bytes throughout draw/stow, not only state changes.
     row['layout']=inspect_slot_layout(r,row['chart'])
    finally:r.close()
    row['playback']=observe_clock(g,0x6c2d9f0)
    if True:
     r=Reader(*g[:3])
     try:
      row['equipment']=capture(r,count==0)
      control=int(row['equipment']['control'],16); ik=r.ptr(control+0x108); row['limb_ik_count']=int.from_bytes(r.read(ik+0xc8,4),'little'); actor=int(row['equipment']['actor'],16);table=r.ptr(actor+0x68);h=r.ptr(table+55*8)
      row['parent_id']=hex(int.from_bytes(r.read(h+0x1c,4),'little'))
     finally:r.close()
    for ch in row['playback'].get('channels',[]):
     for n in ch.get('query_chain',[]):
      name=n.get('embedded_request',{}).get('resource_name',{}).get('text')
      if name:names.add(name)
   except (OSError,ValueError,UnicodeError,KeyError) as e:row['error']=str(e);errors+=1
   f.write(json.dumps(row)+'\n');f.flush();count+=1
   if count%200==0:print(json.dumps({'samples':count,'errors':errors,'elapsed':round(time.monotonic()-start)}),flush=True)
   time.sleep(max(0,start+count*.05-time.monotonic()))
 summary={'path':str(path),'samples':count,'errors':errors,'animations':sorted(names),'seconds':time.monotonic()-start,'read_only':True}
 path.with_suffix('.summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
