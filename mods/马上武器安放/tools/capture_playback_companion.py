from probe_mount import *
from playback_clock_2850 import observe_clock
g=find_game();folder=MOD/'research/draw-stow-left';path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-playback2850.jsonl');start=time.monotonic();count=0;errors=0
with path.open('x',encoding='utf8') as f:
 while time.monotonic()-start<600:
  row={'utc':datetime.now(timezone.utc).isoformat(),'t':time.monotonic()-start}
  try:row.update(observe_clock(g,0x6c2d9f0))
  except (OSError,ValueError,UnicodeError) as e:row['error']=str(e);errors+=1
  f.write(json.dumps(row)+'\n');f.flush();count+=1
  if count%200==0:print(json.dumps({'samples':count,'errors':errors}),flush=True)
  time.sleep(max(0,start+count*.05-time.monotonic()))
print('PLAYBACK_CAPTURE_COMPLETE',path,flush=True)
