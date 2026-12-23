"""Three-second read-only survey of current action-slot time candidates.

Names deliberately describe offsets, not verified playback semantics.
Reacquires player links each sample; never writes or attaches a debugger.
"""
import json
import struct
import time
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame


def main():
    initial = inspect()
    game = find_game()
    survey = initial.get('actor_survey', {})
    if not game or game[0] != initial.get('pid') or not survey.get('stable') or survey.get('identity') != 'Kliff':
        raise ValueError('Stable current Kliff required')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous world anchor')
    anchor = anchors.pop()
    path = ROOT/'research/runtime_observations'/('action_slot_time_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.jsonl')
    start = time.monotonic()
    stable = errors = 0
    with path.open('x', encoding='utf-8') as out:
        out.write(json.dumps({'kind': 'header', 'pid': game[0], 'seconds': 3, 'scope': __doc__})+'\n')
        for index in range(30):
            if time.monotonic()-start >= 3:
                break
            row = {'t': time.monotonic()-start}
            reader = Reader(*game[:3])
            try:
                before = frame(reader, game[1], anchor)
                control = reader.ptr(int(before['controller'], 16)+0xe8)
                holder = reader.ptr(control+0x88)
                slot = reader.ptr(holder+0x88)
                raw = reader.read(slot, 0x118)
                after = frame(reader, game[1], anchor)
                row.update(actor=before['actor'], slot=hex(slot), context=hex(struct.unpack_from('<Q', raw, 0x10)[0]),
                    chart=before['channels'][0]['chart'], raw=raw.hex(),
                    floats={hex(off): struct.unpack_from('<f', raw, off)[0] for off in (0x20,0x24,0x28,0x2c,0x30,0x10c)},
                    integers={hex(off): struct.unpack_from('<Q', raw, off)[0] for off in (0xe0,0xe8)},
                    stable=(before['stable'] and after['stable'] and before['actor']==after['actor']
                        and before['controller']==after['controller'] and before['channels']==after['channels']
                        and reader.ptr(int(before['controller'],16)+0xe8)==control
                        and reader.ptr(control+0x88)==holder and reader.ptr(holder+0x88)==slot
                        and raw[:24]==reader.read(slot,24)
                        and hex(struct.unpack_from('<Q',raw,0x10)[0])==before['channels'][0]['context_pointer']))
                stable += bool(row['stable'])
            except (OSError, ValueError, UnicodeError, struct.error) as exc:
                row['error'] = str(exc)
                errors += 1
            finally:
                reader.close()
            out.write(json.dumps(row)+'\n')
            out.flush()
            time.sleep(max(0, start+(index+1)*.1-time.monotonic()))
    print(json.dumps({'output':str(path), 'stable':stable, 'errors':errors}))


if __name__ == '__main__':
    main()
