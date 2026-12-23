"""Bounded read-only revival capture. Never launches/controls the game.

Fresh published links per frame, no reused actor across loading. JSONL is
flushed for every sample so stopping preserves prior observations. Text names
describe charts. Legacy node fields contain package base data, NOT playback
nodes (RTTI verified). Context +0x3c is a statically traced lookup-key candidate,
not yet a verified animation ID. Maximum 120 seconds.
"""
import argparse
from datetime import datetime, timezone
import json
import struct
import time
from probe_running_game import ROOT, Reader, inspect, find_game
from match_action_name_hashes import name_hash


def frame(reader, base, anchor, ui_candidate=False):
    links=[]
    def link(address):
        value=reader.ptr(address);links.append((address,value));return value
    if ui_candidate:
        root=link(base+0x6c297b8);manager=link(root);user=link(manager+0x58)
        if reader.rtti(manager)['type']!='.?AVClientActorManager@pa@@':raise ValueError('Unexpected candidate manager')
        actor=link(manager+0x50)
    else:
        world=link(base+anchor);manager=link(world+0x30);user=link(manager+0x58)
        actor=link(user+0xd8)
    if reader.rtti(user)['type']!='.?AVClientUserActor@pa@@':raise ValueError('Unexpected user type')
    if reader.rtti(actor)['type']!='.?AVClientChildOnlyInGameActor@pa@@':raise ValueError('Unexpected actor type')
    table=link(actor+0x68);controller=link(table+8*8)
    if reader.rtti(controller)['type']!='.?AVClientCharacterControlActorComponent@pa@@':
        raise ValueError('Controller slot type changed')
    control=link(controller+0xe8);holder=link(control+0x88)
    channels=[];checks=[]
    for channel in (0,1):
        slot=link(holder+0x88+channel*8)
        triple=reader.read(slot,24);checks.append((slot,triple))
        node,chart,context=struct.unpack('<3Q',triple)
        string=link(chart+0x18);buffer=link(string)
        raw=reader.read(buffer,240)
        if b'\0' not in raw:raise ValueError('Chart name exceeds limit')
        name=raw.split(b'\0',1)[0]
        if not name or any(c<32 or c>126 for c in name):raise ValueError('Invalid chart name')
        checks.append((buffer,name+b'\0'))
        cached=reader.read(string+0xc,4);published=reader.read(control+0xdc+4*channel,4)
        checks.extend([(string+0xc,cached),(control+0xdc+4*channel,published)])
        node_bytes=reader.read(node,128);checks.append((node,node_bytes))
        context_bytes=reader.read(context,256);checks.append((context,context_bytes))
        channels.append({'channel':channel,'chart':name.decode('ascii'),
            'name_hash':hex(name_hash(name)),'cached_hash':hex(int.from_bytes(cached,'little')),
            'published_hash':hex(int.from_bytes(published,'little')),
            'node_pointer':hex(node),'node_bytes':node_bytes.hex(),
            'context_pointer':hex(context),'context_bytes':context_bytes.hex(),
            'state_lookup_key_candidate':hex(struct.unpack_from('<I',context_bytes,0x3c)[0]),
            'legacy_node_field_meaning':'ActionChartPackage_BaseData; not current playback node'})
    stable=all(reader.ptr(a)==v for a,v in links) and all(reader.read(a,len(v))==v for a,v in checks)
    return {'actor':hex(actor),'controller':hex(controller),'stable':stable,
            'actor_source':'manager +0x50 candidate; UI role unverified' if ui_candidate else 'user +0xd8',
            'channels':channels,'bytes_read':reader.bytes_read}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seconds',type=int,default=90)
    parser.add_argument('--label',choices=['rehearsal','revival'],required=True)
    args=parser.parse_args()
    if not 1<=args.seconds<=120:raise ValueError('Duration must be 1..120 seconds')
    initial=inspect()  # Validates on-disk EXE hash and both live anchor signatures.
    if initial.get('actor_survey',{}).get('identity')!='Kliff' or not initial['actor_survey'].get('stable'):
        raise ValueError('Start with an already running stable Kliff actor')
    scan=json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors={int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns']
             if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1:raise ValueError('Ambiguous anchor')
    anchor=anchors.pop();game=find_game()
    if not game or game[0]!=initial['pid']:raise ValueError('Process changed')
    folder=ROOT/'research/runtime_observations';folder.mkdir(exist_ok=True)
    path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_'+args.label+'.jsonl')
    count=0;errors=0;unstable=0;start=time.monotonic()
    with path.open('x',encoding='utf-8') as output:
        output.write(json.dumps({'kind':'header','utc':datetime.now(timezone.utc).isoformat(),
            'scope':'Read-only chart/node observations; user labels require confirmation',
            'duration_limit':args.seconds,'pid':game[0],'initial_observation':initial})+'\n');output.flush()
        print('CAPTURE_STARTED '+str(path),flush=True)
        for index in range(args.seconds*10):
            reader=None;row={'t':time.monotonic()-start}
            try:
                reader=Reader(game[0],game[1],game[2]);row.update(frame(reader,game[1],anchor))
                unstable+=not row['stable']
            except (OSError,ValueError,UnicodeError,struct.error) as exc:
                row['error']=str(exc);errors+=1
            finally:
                if reader is not None:reader.close()
            output.write(json.dumps(row)+'\n');output.flush();count+=1
            if index%50==49:
                current=find_game()
                if not current or current[0]!=game[0]:break
                print(json.dumps({'samples':count,'errors':errors,'unstable':unstable}),flush=True)
            time.sleep(max(0,start+(index+1)*0.1-time.monotonic()))
    print(json.dumps({'path':str(path),'samples':count,'errors':errors,'unstable':unstable}),flush=True)


if __name__=='__main__':main()
