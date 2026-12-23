"""Bounded VM_READ-only model tracking against a saved standing baseline.

No input, hooks, native function calls, game memory writes or file deployment.
Stops on process/actor change. Cached model identity is checked before reading
pose/mask; a rebuilt attachment is reported, never treated as the old model.
"""
import argparse
import json
import struct
import time
from datetime import datetime, timezone
from pathlib import Path
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader, find_game

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('--seconds',type=int,default=120,choices=range(1,181))
    args=parser.parse_args()
    baseline=json.loads(args.baseline.read_text(encoding='utf-8'))
    game,anchor=open_session()
    if game[0]!=baseline['pid'] or not baseline['stable_links']:raise ValueError('Baseline process differs or unstable')
    models=[a for a in baseline['attachments'] if 'live_model' in a]
    if not 1<=len(models)<=7:raise ValueError('Unexpected model count')
    path=ROOT/'research/runtime_observations'/('equipment_tableau_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
    start=time.monotonic();samples=errors=changed=0
    with path.open('x',encoding='utf-8') as output:
        output.write(json.dumps({'kind':'header','pid':game[0],'baseline':str(args.baseline),'scope':__doc__})+'\n')
        output.flush();print('CAPTURE_STARTED '+str(path),flush=True)
        for step in range(args.seconds*5):
            if time.monotonic()-start>=args.seconds:break
            if step%5==0:
                current=find_game()
                if not current or current[:3]!=game[:3]:break
            reader=Reader(*game[:3]);row={'t':time.monotonic()-start,'models':[]}
            try:
                world=reader.ptr(game[1]+anchor);manager=reader.ptr(world+0x30);user=reader.ptr(manager+0x58)
                actor=reader.ptr(user+0xd8)
                if actor!=int(baseline['actor'],16):break
                for a in models:
                    live=a['live_model'];record=int(a['address'],16);component=int(live['component'],16)
                    entity=int(live['entity'],16);parameters=int(live['render_parameters'],16)
                    ref=reader.ptr(record+0x28);sub=reader.ptr(ref+8)
                    alive=(sub==component+0x28 and reader.read(sub+0x15,1)==b'\0'
                           and reader.ptr(component)==game[1]+0x5a30c48)
                    if alive:
                        eref=reader.ptr(component+0x60)
                        alive=(reader.ptr(eref+8)==entity+0x28 and reader.read(entity+0x3d,1)==b'\0'
                               and reader.ptr(entity)==game[1]+0x546c4b0
                               and reader.read(entity+0x200,8).hex()==live['fields']['0x200'][:16]
                               and reader.ptr(component+0xb8)==parameters)
                    item={'name':a['name']['text'],'same_model':alive}
                    if alive:
                        raw=reader.read(entity+0x1cc,44)
                        item.update(local_transform=raw.hex(),values=struct.unpack('<10f2h',raw),
                                    mask=int.from_bytes(reader.read(parameters+0x158,4),'little'),
                                    original_pose=raw.hex()==live['local_transform'],
                                    same_parent=reader.ptr(entity+0x80)==int(live['parent_ref'],16),
                                    same_sockets=reader.read(entity+0x258,8).hex()==live['sockets'])
                        item['inherit_flags']=reader.read(entity+0x1a0,3).hex()
                        item['component_enabled']=reader.read(component+0x58,1)[0]
                        item['opacity']=struct.unpack('<f',reader.read(component+0xf4,4))[0]
                        render=reader.ptr(component+0x1c0);render_state=reader.ptr(render+0x1c0)
                        item['render_flags']=int.from_bytes(reader.read(render_state+0x1f8,4),'little')
                    row['models'].append(item)
                changed+=any(not x.get('original_pose',True) for x in row['models'])
            except (OSError,ValueError) as exc:row['error']=str(exc);errors+=1
            finally:reader.close()
            output.write(json.dumps(row)+'\n');output.flush();samples+=1
            time.sleep(max(0,start+(step+1)*.2-time.monotonic()))
        output.write(json.dumps({'kind':'summary','samples':samples,'changed_pose_samples':changed,'errors':errors})+'\n')
    print(json.dumps({'output':str(path),'samples':samples,'changed_pose_samples':changed,'errors':errors}),flush=True)

if __name__=='__main__':main()
