"""Bounded 120-second read-only resource transition capture, no game inputs."""
import json
import time
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game
from probe_context_resources import observe

def main():
    initial=inspect();game=find_game()
    if not game or game[0]!=initial.get('pid') or initial.get('actor_survey',{}).get('identity')!='Kliff':
        raise ValueError('Stable running Kliff required')
    scan=json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors={int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1:raise ValueError('Ambiguous anchor')
    anchor=anchors.pop();start=time.monotonic();errors=0;stable=0
    path=ROOT/'research/runtime_observations'/('standup_resources_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
    with path.open('x',encoding='utf-8') as output:
        output.write(json.dumps({'kind':'header','utc':datetime.now(timezone.utc).isoformat(),'pid':game[0],'duration':120})+'\n')
        print('CAPTURE_STARTED '+str(path),flush=True)
        for i in range(1200):
            if time.monotonic()-start>=120:break
            reader=None;row={'t':time.monotonic()-start}
            try:
                reader=Reader(*game[:3]);row.update(observe(reader,game[1],anchor));stable+=bool(row['stable'])
            except (OSError,ValueError,UnicodeError) as exc:row['error']=str(exc);errors+=1
            finally:
                if reader is not None:reader.close()
            output.write(json.dumps(row)+'\n');output.flush()
            if i%50==49:print(json.dumps({'samples':i+1,'stable':stable,'errors':errors}),flush=True)
            time.sleep(max(0,start+(i+1)*0.1-time.monotonic()))
    print(json.dumps({'path':str(path),'stable':stable,'errors':errors}),flush=True)

if __name__=='__main__':main()
