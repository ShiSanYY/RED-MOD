"""Read only the statically referenced body receiver links; never invoke code."""
from datetime import datetime, timezone
import json
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame


def main():
    initial = inspect()
    if initial.get('actor_survey', {}).get('identity') != 'Kliff' or not initial['actor_survey'].get('stable'):
        raise ValueError('Stable Kliff required')
    game = find_game()
    if not game or game[0] != initial['pid']:
        raise ValueError('Game changed')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'], 16) for p in scan['patterns']
               if p['role'] == 'WorldSystem' and len(p['hits']) == 1}
    if len(anchors) != 1:
        raise ValueError('Ambiguous world anchor')
    anchor = anchors.pop()
    reader = Reader(*game[:3])
    checks = []
    def ptr(address):
        value = reader.ptr(address)
        checks.append((address, value))
        return value
    try:
        before = frame(reader, game[1], anchor)
        if not before['stable']:
            raise ValueError('Actor snapshot changed')
        actor, controller = int(before['actor'], 16), int(before['controller'], 16)
        result = {'scope': 'Structural receiver candidates only; no playback validation',
                  'actor': before['actor'], 'controller': before['controller'], 'members': []}
        for offset in (0x110, 0x130):
            target = ptr(controller + offset)
            item = {'controller_offset': hex(offset), 'address': hex(target)}
            if target:
                try:
                    item['rtti'] = reader.rtti(target)
                except (OSError, ValueError, UnicodeError) as exc:
                    item['rtti_error'] = str(exc)
                # The submit code reads both receiver[0]->+8 and receiver+8.
                first = ptr(target)
                direct_actor = ptr(target + 8)
                item['direct_actor_matches'] = direct_actor == actor
                item['first_pointer'] = hex(first)
                try:
                    item['first_pointer_rtti'] = reader.rtti(first)
                    item['first_owner_actor_matches'] = ptr(first + 8) == actor
                except (OSError, ValueError, UnicodeError) as exc:
                    item['first_pointer_error'] = str(exc)
                resource = ptr(target + 0xe8)
                item['resource_candidate'] = hex(resource)
                if resource and offset == 0x110:
                    try:
                        item['resource_rtti'] = reader.rtti(resource)
                        # Prefix is observational only: no field meanings assumed.
                        item['resource_prefix'] = reader.read(resource, 256).hex()
                        if item['resource_rtti']['type'] == '.?AVAnimationMetaData@pa@@':
                            holder = ptr(resource + 0x180)
                            buffer = ptr(holder)
                            raw = reader.read(buffer, 240)
                            encoded = raw.split(b'\0', 1)[0]
                            if len(encoded) == 240 or not encoded or not all(32 <= v < 127 for v in encoded):
                                raise ValueError('Metadata name candidate is not bounded ASCII')
                            item['metadata_name_candidate'] = encoded.decode('ascii')
                    except (OSError, ValueError, UnicodeError) as exc:
                        item['resource_error'] = str(exc)
            result['members'].append(item)
        after = frame(reader, game[1], anchor)
        result['stable'] = after['stable'] and after['actor'] == before['actor'] and after['controller'] == before['controller'] and all(reader.ptr(a) == v for a, v in checks)
        result['bytes_read'] = reader.bytes_read
    finally:
        reader.close()
    result['utc'] = datetime.now(timezone.utc).isoformat()
    path = ROOT/'research/runtime_observations'/('body_receiver_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **result}, indent=2))


if __name__ == '__main__':
    main()
