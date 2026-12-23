"""Audit raw capture byte changes and freshly linked object RTTI; read only."""
import json
from collections import defaultdict
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame


def main():
    source=ROOT/'research/runtime_observations/20260907T072238732200Z_revival.jsonl'
    groups=defaultdict(list)
    for line in source.read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        if not row.get('stable') or row.get('error'):continue
        for channel in row['channels']:
            groups[(channel['channel'],channel['node_pointer'])].append((row['t'],bytes.fromhex(channel['node_bytes'])))
    report={'source':str(source),'scope':'slot[0] object semantics unconfirmed; legacy node labels are not animation IDs','objects':[]}
    for (channel,address),samples in groups.items():
        report['objects'].append({'channel':channel,'legacy_node_pointer':address,'samples':len(samples),
            'distinct_snapshots':len({b for _,b in samples}),
            'varying_byte_offsets':[hex(i) for i in range(128) if len({b[i] for _,b in samples})>1]})
    initial=inspect()
    report['live_status']=initial.get('status')
    game=find_game()
    if game and game[0]==initial.get('pid'):
        scan=json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
        anchors={int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
        if len(anchors)!=1:raise ValueError('Ambiguous anchor')
        reader=Reader(*game[:3])
        try:
            observed=frame(reader,game[1],anchors.pop())
            if not observed['stable']:raise ValueError('Unstable initial links')
            report['live_objects']=[]
            for channel in observed['channels']:
                item={'channel':channel['channel'],'chart':channel['chart']}
                for label in ('node_pointer','context_pointer'):
                    try:item[label]=reader.rtti(int(channel[label],16))
                    except (OSError,ValueError,UnicodeError) as exc:item[label]={'error':str(exc)}
                report['live_objects'].append(item)
        finally:reader.close()
    path=ROOT/'research/revival_object_audit.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
