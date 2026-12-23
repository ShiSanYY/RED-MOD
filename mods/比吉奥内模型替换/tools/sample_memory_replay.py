"""Read-only, bounded 60-second census of the current actor's helmet parts."""
import hashlib
import json
import struct
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / '无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game


def sample(reader, base):
    world = reader.ptr(base + 0x6c2d9f0)
    user = reader.ptr(reader.ptr(world + 0x30) + 0x58)
    actor = reader.ptr(user + 0xd8)
    control = reader.ptr(reader.ptr(actor + 0x68) + 0x40)
    state = reader.ptr(reader.ptr(reader.ptr(control + 0x130)) + 8) - 0x28
    node = reader.ptr(state + 0xa0)
    wrapper = reader.ptr(node + 0x18)
    path_ptr, path_len = struct.unpack('<QI', reader.read(wrapper, 12))
    assert 0 < path_len < 512
    appearance = reader.read(path_ptr, path_len).decode('ascii')
    data, count = struct.unpack('<QI', reader.read(node + 0x58, 12))
    assert count <= 96
    helmets = []
    for index in range(count):
        _, owner = struct.unpack('<QQ', reader.read(data + 16 * index, 16))
        try:
            name_wrapper = reader.ptr(owner + 0x40)
            name_ptr, name_len = struct.unpack('<QI', reader.read(name_wrapper, 12))
            if not 0 < name_len < 160:
                continue
            name = reader.read(name_ptr, name_len).decode('ascii')
            if '_hel_' in name:
                helmets.append(name)
        except (OSError, ValueError, UnicodeError):
            continue
    return appearance, tuple(sorted(helmets))


def main():
    game = find_game()
    assert game, 'Game not running'
    assert hashlib.sha256(Path(game[3]).read_bytes()).hexdigest() == \
           'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
    events = []
    previous = None
    start = time.monotonic()
    print('READY', flush=True)
    while time.monotonic() - start < 60:
        reader = Reader(*game[:3])
        try:
            elapsed = round(time.monotonic() - start, 3)
            try:
                appearance, helmets = sample(reader, game[1])
                state = (appearance, helmets)
                if state != previous:
                    events.append({'second': elapsed, 'appearance': appearance,
                                   'helmets': list(helmets)})
                    previous = state
            except (OSError, ValueError, AssertionError) as exc:
                events.append({'second': elapsed, 'error': str(exc)})
        finally:
            reader.close()
        time.sleep(0.1)
    result = {'pid': game[0], 'read_only': True, 'duration_seconds': 60,
              'events': events}
    out = ROOT / 'research/memory-replay'
    out.mkdir(exist_ok=True)
    path = out / ('active-parts-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.json')
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'path': str(path), 'event_count': len(events),
                      'events': events[:30]}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
