"""Read only the menu toggle event identified by CFA5D0 registration.

No UI methods or event setters are invoked. Save only inside this Mod project.
"""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT


def observe():
    game, _ = open_session()
    reader = Reader(*game[:3])
    checks = []
    def read(at, n):
        value = reader.read(at, n)
        checks.append((at, value))
        return value
    def pointer(at):
        return struct.unpack('<Q', read(at, 8))[0]
    try:
        root = pointer(game[1] + 0x6c297b8)
        service = pointer(root + 0xb0)
        world = pointer(game[1] + 0x6c297b0)
        if pointer(world + 0x28) != service:
            raise ValueError('Stage emitter and UI subscription use different services')
        event = pointer(service + 0x8c8)
        report = {'pid': game[0], 'root': hex(root), 'service': hex(service), 'event': hex(event),
                  'event_rtti': reader.rtti(event), 'subscribers': [], 'read_only': True}
        raw = read(event, 0x60)
        report['event_bytes'] = raw.hex()
        report['event_qwords'] = {hex(i): hex(struct.unpack_from('<Q', raw, i)[0]) for i in range(0, len(raw), 8)}
        array, count, capacity = struct.unpack_from('<QII', raw, 0x40)
        if not 0 <= count <= capacity <= 64:
            raise ValueError('Subscriber array outside bounds')
        for i in range(count):
            entry = read(array + 32 * i, 32)
            owner, function, extra, flags = struct.unpack('<4Q', entry)
            item = {'index': i, 'owner': hex(owner), 'function': hex(function),
                    'function_rva': hex(function-game[1]), 'extra': hex(extra), 'flags': hex(flags)}
            item['owner_rtti'] = reader.rtti(owner)
            report['subscribers'].append(item)
        report['links_stable'] = all(reader.read(at, len(raw)) == raw for at, raw in checks)
        report['bytes_read'] = reader.bytes_read
        return report
    finally:
        reader.close()


if __name__ == '__main__':
    report = observe()
    name = 'menu_return_event_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json'
    path = ROOT / 'research/runtime_observations' / name
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(path), **report}, indent=2))
