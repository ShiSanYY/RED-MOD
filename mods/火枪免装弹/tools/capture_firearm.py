"""Read-only chart and playback capture. No injection, debugger or game input."""
import argparse
import ctypes
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(ROOT.parent/'冥想功能/tools'))
from probe_running_game import Reader, inspect, find_game
from probe_playback_clock import observe_clock
from capture_revival_state import frame

def inspect_slot_layout(reader, chart_frame):
    """Read current slots and child headers; every label is an offset candidate."""
    controller=int(chart_frame['controller'],16)
    control=reader.ptr(controller+0xe8);holder=reader.ptr(control+0x88)
    result=[]
    for ch in chart_frame['channels']:
        slot=reader.ptr(holder+0x88+ch['channel']*8)
        raw=reader.read(slot,0x118)
        if struct.unpack_from('<Q',raw,0x10)[0]!=int(ch['context_pointer'],16):
            raise ValueError('Slot changed during layout sample')
        state=struct.unpack_from('<Q',raw,0x18)[0]
        item={'channel':ch['channel'],'slot':hex(slot),'slot_bytes':raw.hex(),'state_18':hex(state)}
        if state>=0x10000:
            state_raw=reader.read(state,0x58)
            item['state_bytes']=state_raw.hex()
            for off,size in ((0x38,128),(0x40,128)):
                ptr=struct.unpack_from('<Q',state_raw,off)[0]
                if ptr>=0x10000:
                    item['child_'+hex(off)]={'address':hex(ptr),'bytes':reader.read(ptr,size).hex()}
            if reader.read(state,len(state_raw))!=state_raw:raise ValueError('State changed during layout sample')
        item['identity_stable']=reader.read(slot,0x20)==raw[:0x20]
        result.append(item)
    return result

def saved_chart_layout(game, source):
    source=source.resolve()
    if not source.is_relative_to(ROOT/'research/runtime_observations'):raise ValueError('Not local evidence')
    rows=[json.loads(line) for line in source.read_text().splitlines()]
    if rows[0]['initial']['pid']!=game[0] or int(rows[0]['initial']['module_base'],16)!=game[1]:
        raise ValueError('Saved capture belongs to another process')
    chosen=next(c for row in reversed(rows) if row.get('association_stable') for c in row['chart']['channels']
                if c['chart']=='upperaction/1_pc/2_phw/sub_pistol_upper')
    package=int(chosen['node_pointer'],16)
    reader=Reader(*game[:3])
    try:
        # Validate recorded resource identity before any use of saved addresses.
        wrapper=reader.ptr(package+0x18);chars=reader.ptr(wrapper)
        name=reader.read(chars,128).split(b'\0')[0].decode('ascii')
        if name!=chosen['chart']:raise ValueError('Saved resource identity no longer valid: '+name)
        header=reader.read(package+0x230,32)
        table=reader.ptr(package+0x238)
        report={'pid':game[0],'chart':name,'package':hex(package),'header_230':header.hex(),'table_238':hex(table),'entries':[],
                'scope':'Read-only bounded candidates; no assumption that table indices equal state IDs.'}
        local_bytes=next((ROOT/'research/extracted').rglob('sub_pistol_upper.paac')).read_bytes()
        for idx in range(590,630):
            ptr=reader.ptr(table+idx*8)
            item={'index':idx,'pointer':hex(ptr)}
            if ptr>=0x10000:
                raw=reader.read(ptr,0x58);item['bytes']=raw.hex()
                config=struct.unpack_from('<Q',raw,0x38)[0]
                if config>=0x10000:
                    block=reader.read(config,0xa0);item['config']=hex(config);item['config_bytes']=block.hex()
                    matches=[m.start() for m in re.finditer(re.escape(block),local_bytes)]
                    item['exact_file_matches']=[hex(o) for o in matches]
                if reader.ptr(table+idx*8)!=ptr or reader.read(ptr,0x58)!=raw:raise ValueError('Table changed during read')
            report['entries'].append(item)
        if reader.read(package+0x230,32)!=header or reader.ptr(package+0x18)!=wrapper or reader.ptr(wrapper)!=chars:
            raise ValueError('Resource changed during snapshot')
    finally:reader.close()
    output=ROOT/'research/runtime_observations'/('chart_layout_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'path':str(output),'header':report['header_230'],'entries':[{k:v for k,v in e.items() if k in ('index','exact_file_matches')} for e in report['entries']]},indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seconds',type=int,default=2)
    p.add_argument('--label',default='preflight')
    p.add_argument('--layout',action='store_true',help='Read extra current state headers; no writes')
    p.add_argument('--saved-chart-layout',type=Path)
    p.add_argument('--stop-file',type=Path,help='Stop when this project-local marker appears; maximum 10 minutes')
    a=p.parse_args()
    if not 1<=a.seconds<=(600 if a.stop_file else 60) or not re.fullmatch('[a-z0-9_]{1,40}',a.label):
        raise ValueError('Invalid duration or label')
    if a.stop_file:
        a.stop_file=a.stop_file.resolve()
        if not a.stop_file.is_relative_to(ROOT/'research/runtime_observations') or a.stop_file.exists():
            raise ValueError('Stop marker must be a new path in this mod observations folder')
    initial=inspect()
    game=find_game()
    actor=initial.get('actor_survey',{})
    if not game or game[0]!=initial.get('pid') or not actor.get('stable') or actor.get('identity') not in ('Kliff','Damiane','Oongka'):
        raise ValueError('Requires stable identified player: '+str(actor))
    if a.saved_chart_layout:
        saved_chart_layout(game,a.saved_chart_layout)
        return
    scan=json.loads((ROOT.parent/'冥想功能/research/runtime_candidate_scan.json').read_text())
    anchors={int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1:raise ValueError('Ambiguous world anchor')
    anchor=anchors.pop()
    ui=ctypes.WinDLL('user32')
    ui.GetForegroundWindow.restype=ctypes.c_void_p
    ui.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
    ui.GetAsyncKeyState.argtypes=[ctypes.c_int];ui.GetAsyncKeyState.restype=ctypes.c_short
    folder=ROOT/'research/runtime_observations';folder.mkdir(exist_ok=True)
    path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'_'+a.label+'.jsonl')
    errors=stable=0; names=set();charts=set(); count=0
    start=time.monotonic()
    with path.open('x',encoding='utf-8') as out:
        out.write(json.dumps({'kind':'header','initial':initial,'scope':__doc__,'seconds':a.seconds})+'\n');out.flush()
        print('CAPTURE_STARTED '+str(path),flush=True)
        for tick in range(a.seconds*10):
            if time.monotonic()-start>=a.seconds:break
            if a.stop_file and a.stop_file.exists():break
            if tick%10==0 and find_game()!=game:break
            row={'t':time.monotonic()-start}
            try:
                fg=ctypes.c_uint32()
                ui.GetWindowThreadProcessId(ui.GetForegroundWindow(),ctypes.byref(fg))
                row['game_focused']=fg.value==game[0]
                row['mouse_left']=row['game_focused'] and bool(ui.GetAsyncKeyState(1)&0x8000)
                row['mouse_right']=row['game_focused'] and bool(ui.GetAsyncKeyState(2)&0x8000)
                reader=Reader(*game[:3])
                try:
                    row['chart']=frame(reader,game[1],anchor)
                    if a.layout:row['layout']=inspect_slot_layout(reader,row['chart'])
                finally:reader.close()
                row['playback']=observe_clock(game,anchor)
                row['association_stable']=row['chart']['stable'] and row['playback']['links_stable'] and row['chart']['actor']==row['playback']['actor']
                stable+=bool(row['association_stable'])
                if row['association_stable']:
                    for ch in row['chart']['channels']:charts.add(ch['chart'])
                    for ch in row['playback']['channels']:
                        for node in ch.get('query_chain',[]):
                            name=node.get('embedded_request',{}).get('resource_name',{}).get('text')
                            if name:names.add(name)
            except (OSError,ValueError,UnicodeError) as exc:
                row['error']=str(exc);errors+=1
            out.write(json.dumps(row)+'\n');out.flush();count+=1
            time.sleep(max(0,start+(tick+1)*.1-time.monotonic()))
    summary={'path':str(path),'samples':count,'stable':stable,'errors':errors,'charts':sorted(charts),'animations':sorted(names),
             'limitation':'Separate reads are temporal correlation, not an atomic snapshot; no semantic state conclusions.'}
    path.with_suffix('.summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)
    if errors==count or not stable:raise SystemExit(2)

if __name__=='__main__':main()
