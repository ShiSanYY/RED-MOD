"""Bounded read-only baseline. User controls the game; no writes or calls."""
import json,time
from datetime import datetime,timezone
from probe_resources import observe,find_game,ROOT
game=find_game()
if not game:raise RuntimeError('Game is not running')
first=observe(game)
folder=ROOT/'research/runtime'
path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_baseline.jsonl')
start=time.monotonic();errors=0
with path.open('x',encoding='utf-8') as output:
    output.write(json.dumps({'kind':'header','pid':game[0],'first':first})+'\n');output.flush()
    print('READ_ONLY_CAPTURE_STARTED '+str(path),flush=True)
    for i in range(360):
        try:
            row=observe(game,verify=False)
            compact={k:v for k,v in row.items() if k not in ('components','actor_prefix')}
            compact['t']=time.monotonic()-start
            output.write(json.dumps(compact)+'\n');output.flush()
        except (OSError,ValueError) as exc:
            errors+=1;output.write(json.dumps({'t':time.monotonic()-start,'error':str(exc)})+'\n');output.flush()
            if errors>=3:break
        time.sleep(max(0,start+(i+1)*0.5-time.monotonic()))
print(json.dumps({'output':str(path),'errors':errors,'seconds':time.monotonic()-start}),flush=True)
