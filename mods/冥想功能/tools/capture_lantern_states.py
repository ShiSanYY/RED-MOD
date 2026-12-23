"""Bounded readonly lantern snapshots while the user uses original controls."""
import argparse,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--seconds',type=int,default=180,choices=range(1,181))
args=p.parse_args()
out=ROOT/'research/runtime_observations'/('lantern_timeline_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
start=time.monotonic();last=None;pid=None;samples=0
with out.open('x',encoding='utf-8') as f:
    print('CAPTURE_STARTED '+str(out),flush=True)
    while time.monotonic()-start<args.seconds:
        result=subprocess.run([sys.executable,str(ROOT/'tools/probe_equipment_light.py')],cwd=ROOT,capture_output=True,text=True,timeout=12)
        if result.returncode:
            f.write(json.dumps({'error':result.stderr,'t':time.monotonic()-start})+'\n');print('CAPTURE_STOPPED_READ_ERROR',flush=True);break
        summary=json.loads(result.stdout);data=json.loads(Path(summary['output']).read_text(encoding='utf-8'))
        if pid is None:pid=data['pid']
        if data['pid']!=pid:print('CAPTURE_STOPPED_PROCESS_CHANGED',flush=True);break
        effects=[{'scene':s['scene'],'component':c['address'],'name':c['effect_name'],'params':c['parameter_address']}
                 for s in data['scenes'] if s['lantern_descendant'] for c in s['components'] if 'effect_name' in c]
        row={'t':round(time.monotonic()-start,3),'pid':pid,'snapshot':summary['output'],'stable':data['stable_links'],'effects':effects}
        f.write(json.dumps(row)+'\n');f.flush();samples+=1
        signature=json.dumps(effects,sort_keys=True)
        if signature!=last:print(json.dumps(row),flush=True);last=signature
        time.sleep(max(0,start+samples-time.monotonic()))
print(json.dumps({'output':str(out),'samples':samples}),flush=True)
