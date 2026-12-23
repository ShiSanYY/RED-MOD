"""Bounded read-only snapshots of verified player components.

Does not launch, inject, call game functions, send input or write game memory.
No inferred state IDs or writable fields are produced.
"""
import argparse
import ctypes
from datetime import datetime, timezone
import json
import re
import struct
import time
from probe_running_game import ROOT, Reader, inspect


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--label',required=True)
    parser.add_argument('--seconds',type=int,default=15)
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9_-]{1,40}',args.label) or not 1<=args.seconds<=20:
        raise ValueError('Invalid label or duration; maximum 20 seconds')
    initial=inspect()
    if initial.get('actor_survey',{}).get('identity')!='Kliff' or not initial['actor_survey']['stable']:
        raise ValueError('Requires a stable, identified Kliff actor')
    # Resolve fresh for every run; never reuse addresses from a past session.
    pid=initial['pid'];base=int(initial['module_base'],16)
    from probe_running_game import find_game
    game=find_game()
    if not game or game[0]!=pid:raise ValueError('Process changed during setup')
    size=game[2]
    actor=int(next(o['address'] for o in initial['objects'] if o['candidate']=='controlled_actor'),16)
    user=int(next(o['address'] for o in initial['objects'] if o['candidate']=='user_actor'),16)
    roots=[]
    for comp in initial['actor_survey']['components']:
        kind=comp['rtti']['type']
        if any(s in kind for s in ('CharacterControlActor','InputActor','GamePlayStateActor','FrameEventActor')):
            roots.append({'name':kind,'address':int(comp['address'],16),'type':kind,'parent':None})
    reader=Reader(pid,base,size)
    try:
        ccc=next(r['address'] for r in roots if 'CharacterControlActor' in r['name'])
        for offset in (0xc8,0xe0,0xe8,0x120,0x130):
            ptr=reader.ptr(ccc+offset)
            try:reader.read(ptr,512)
            except (OSError,ValueError):continue
            try:kind=reader.rtti(ptr)['type']
            except (OSError,ValueError,UnicodeError):kind=None
            roots.append({'name':f'control_member_{offset:x}','address':ptr,'type':kind,'parent':[ccc,offset]})
    finally:reader.close()
    report={'started_utc':datetime.now(timezone.utc).isoformat(),'pid':pid,'label':args.label,
            'scope':'Read-only temporal correlation, not state semantics',
            'roots':roots,'samples':[],'initial_observation':initial,'aborted':None}
    start=time.monotonic()
    ui=ctypes.WinDLL('user32')
    ui.GetForegroundWindow.restype=ctypes.c_void_p
    ui.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
    ui.GetAsyncKeyState.argtypes=[ctypes.c_int];ui.GetAsyncKeyState.restype=ctypes.c_short
    print('SAMPLING '+args.label,flush=True)
    for index in range(args.seconds*10):
        reader=None
        try:
            reader=Reader(pid,base,size)
            if reader.ptr(user+0xd8)!=actor:raise ValueError('Controlled actor changed')
            values={}
            for root in roots:
                if root['parent'] and reader.ptr(sum(root['parent']))!=root['address']:
                    raise ValueError('Observed member replaced: '+root['name'])
                if root['type'] and reader.rtti(root['address'])['type']!=root['type']:
                    raise ValueError('Observed component type changed')
                values[root['name']]=reader.read(root['address'],512).hex()
            if reader.ptr(user+0xd8)!=actor:raise ValueError('Actor changed during sample')
            foreground_pid=ctypes.c_uint32()
            ui.GetWindowThreadProcessId(ui.GetForegroundWindow(),ctypes.byref(foreground_pid))
            report['samples'].append({'t':time.monotonic()-start,'data':values,'bytes_read':reader.bytes_read,
                                     'game_focused':foreground_pid.value==pid,
                                     'space_down':bool(ui.GetAsyncKeyState(32)&0x8000),
                                     'left_mouse_down':bool(ui.GetAsyncKeyState(1)&0x8000)})
        except (OSError,ValueError,UnicodeError) as exc:
            report['aborted']=str(exc)
            break
        finally:
            if reader is not None:reader.close()
        time.sleep(max(0,start+(index+1)*0.1-time.monotonic()))
    variations=[]
    for root in roots:
        blocks=[bytes.fromhex(s['data'][root['name']]) for s in report['samples']]
        if not blocks:continue
        fields=[]
        for offset in range(0,512,4):
            vals=[struct.unpack_from('<I',b,offset)[0] for b in blocks]
            unique=list(dict.fromkeys(vals))
            if len(unique)>1:fields.append({'offset':hex(offset),'distinct_count':len(unique),'first_values':unique[:16]})
        variations.append({'root':root['name'],'changing_u32':fields})
    report['variations']=variations
    folder=ROOT/'research/action_samples';folder.mkdir(exist_ok=True)
    path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_'+args.label+'.json')
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'path':str(path),'samples':len(report['samples']),'aborted':report['aborted'],
                      'roots':[{'name':r['name'],'type':r['type']} for r in roots],
                      'changing_fields':sum(len(v['changing_u32']) for v in variations)},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
