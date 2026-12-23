"""Read-only controller virtual dispatch slots; no debugger or function calls."""
from datetime import datetime, timezone
import json
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame

def main():
    initial = inspect()
    game = find_game()
    if not game or game[0] != initial.get('pid') or initial.get('actor_survey', {}).get('identity') != 'Kliff':
        raise ValueError('Stable Kliff required')
    scan = json.loads((ROOT / 'research/runtime_candidate_scan.json').read_text())
    anchors = {int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous anchor')
    anchor = anchors.pop()
    reader = Reader(*game[:3])
    try:
        before = frame(reader, game[1], anchor)
        if not before['stable']:
            raise ValueError('Unstable snapshot')
        controller, actor = int(before['controller'],16), int(before['actor'],16)
        vtable = reader.ptr(controller)
        if reader.ptr(controller+8) != actor or not game[1] <= vtable < game[1]+game[2]:
            raise ValueError('Controller ownership or vtable differs')
        slots = []
        for offset in (0x240,0x2a8,0x2c8,0x328):
            target = reader.ptr(vtable+offset)
            if not game[1] <= target < game[1]+game[2]:
                raise ValueError('Target outside image')
            slots.append({'slot':hex(offset),'rva':hex(target-game[1]),
                          'prefix':reader.read(target,16).hex()})
        after = frame(reader, game[1], anchor)
        stable = (after['stable'] and before['actor']==after['actor']
                  and before['controller']==after['controller']
                  and reader.ptr(controller)==vtable and reader.ptr(controller+8)==actor
                  and all(reader.ptr(vtable+int(s['slot'],16))==game[1]+int(s['rva'],16) for s in slots))
        report = {'pid':game[0], 'controller':hex(controller), 'vtable_rva':hex(vtable-game[1]),
                  'slots':slots,'stable':stable,'bytes_read':reader.bytes_read,
                  'debugger_started':False,'function_called':False}
    finally:
        reader.close()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path = ROOT / 'research/runtime_observations' / ('animation_dispatch_'+stamp+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path),**report},indent=2))
    if not stable:
        raise ValueError('Snapshot changed; discard slot interpretation')

if __name__ == '__main__': main()
