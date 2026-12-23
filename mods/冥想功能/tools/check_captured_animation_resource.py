"""Read type/name of the recorded resource only in the same validated process.

Recorded resource pointers are observational candidates, never reusable handles.
No reads from the expired stack descriptor and no reference-count modification.
"""
import json
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game


def main():
    capture = json.loads((ROOT/'research/body_submit_capture_decoded.json').read_text(encoding='utf-8'))
    session = json.loads((ROOT/'research/debugger/body_submit_20260907T091641176986Z.json').read_text(encoding='utf-8'))
    initial = inspect()
    game = find_game()
    if not game or game[0] != session['target_pid'] or game[0] != initial.get('pid'):
        raise ValueError('Captured process is no longer current')
    reader = Reader(*game[:3])
    result = {'scope': __doc__, 'utc': datetime.now(timezone.utc).isoformat()}
    try:
        resource = int(capture['resource_reference_at_18'],16)
        result['address'] = hex(resource)
        kind = reader.rtti(resource)
        result['rtti'] = kind
        header = reader.read(resource, 0x98)
        result['prefix'] = header.hex()
        holder = reader.ptr(resource+0x18)
        buffer = reader.ptr(holder)
        raw = reader.read(buffer,240)
        value = raw.split(b'\0',1)[0]
        if not value or len(value)==240 or not all(32<=v<127 for v in value):
            raise ValueError('Name is not bounded ASCII')
        result['name_candidate'] = value.decode('ascii')
        result['structural_stable'] = reader.rtti(resource)==kind and reader.ptr(resource+0x18)==holder and reader.ptr(holder)==buffer and reader.read(buffer,len(value)+1)==value+b'\0'
        result['limitation'] = 'Later read, not atomic with breakpoint capture; no lifetime ownership proof'
    except (ValueError,OSError,UnicodeError) as exc:
        result['error'] = str(exc)
    finally:
        result['bytes_read'] = reader.bytes_read
        reader.close()
    path = ROOT/'research/debugger'/('captured_resource_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path),**result},indent=2))


if __name__=='__main__':main()
