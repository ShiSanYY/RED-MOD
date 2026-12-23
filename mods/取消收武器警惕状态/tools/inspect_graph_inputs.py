"""Read current basic-chart linked records via statically traced array layouts."""
import json
import struct
from datetime import datetime, timezone
from capture_alert import ROOT, Reader, inspect, find_game, frame


def main():
    initial = inspect(); game = find_game()
    if not game or initial.get('pid') != game[0] or not initial.get('actor_survey', {}).get('stable'):
        raise ValueError('Stable current player required')
    scan = json.loads((ROOT.parent/'冥想功能/research/runtime_candidate_scan.json').read_text())
    anchors = {int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1: raise ValueError('Ambiguous world anchor')
    r = Reader(*game[:3])
    try: snapshot = frame(r,game[1],anchors.pop())
    finally: r.close()
    if not snapshot['stable']: raise ValueError('Unstable chart')
    saved=json.loads((ROOT/'research/runtime_observations/chart_map_20260908T143139860903Z.json').read_text())
    selected=list(snapshot['channels'])
    if saved['initial']['pid']==game[0] and saved['initial']['module_base']==hex(game[1]):
        for chart in saved['charts']:
            if not any(c['chart']==chart['chart'] for c in selected):
                selected.append({'chart':chart['chart'],'node_pointer':chart['package']})
    charts = []
    for ch in selected:
        indices = {'upperaction/1_pc/1_phm/basic_upper':[0,164,165],
                   'loweraction/1_pc/1_phm/basic_lower':[0,1,2,3,419,453,455]}.get(ch['chart'])
        if indices is None: continue
        package=int(ch['node_pointer'],16); rows=[]
        for index in indices:
            r=Reader(*game[:3])
            try:
                live_name=r.read(r.ptr(r.ptr(package+0x18)),128).split(b'\0')[0].decode('ascii')
                if live_name!=ch['chart']: raise ValueError('Saved resource identity changed')
                table=r.ptr(package+0x238);count=int.from_bytes(r.read(package+0x240,4),'little')
                if index>=count or count>4096: raise ValueError('Count changed')
                state=r.ptr(table+index*8)
                if r.ptr(state+0x10)!=package: raise ValueError('State owner mismatch')
                graph=r.ptr(state+0x18);raw=r.read(graph,0x118)
                first,n=struct.unpack_from('<H',raw,0xe0)[0],struct.unpack_from('<H',raw,0xe4)[0]
                if n>64 or first+n>65535: raise ValueError('Bounded input count exceeded')
                header=r.read(package+0x100,0x100)
                inputs=r.ptr(package+0x158);direct=r.ptr(package+0x138);indirect=r.ptr(package+0x148)
                records=[]
                for j in range(first,first+n):
                    record=r.read(inputs+j*0x1c,0x1c);flags=record[0x19];ref=struct.unpack_from('<H',record,0xc)[0]
                    item={'index':j,'raw':record.hex(),'flags_19':flags,'ref_c':ref}
                    if flags&0x31 and not flags&2:
                        item['direct_34']=r.read(direct+ref*0x34,0x34).hex()
                    elif not flags&8:
                        item['indirect_8']=r.read(indirect+ref*8,8).hex()
                    records.append(item)
                if r.read(graph,0x118)!=raw or r.ptr(state+0x18)!=graph or r.ptr(package+0x238)!=table or r.read(package+0x100,0x100)!=header:
                    raise ValueError('Graph changed')
                rows.append({'state_index':index,'graph':hex(graph),'raw':raw.hex(),'package_header_100':header.hex(),'records':records})
            finally:r.close()
        charts.append({'chart':ch['chart'],'package':hex(package),'rows':rows})
    if not charts: raise ValueError('No verified basic chart available in this process')
    target=ROOT/'research/runtime_observations'/('graph_inputs_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.write_text(json.dumps({'initial':initial,'scope':__doc__,'charts':charts},indent=2),encoding='utf-8')
    print(json.dumps({'output':str(target),'charts':charts},indent=2))


if __name__=='__main__':main()
