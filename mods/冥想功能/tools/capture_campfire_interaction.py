"""30 second bounded interaction capture; PROCESS_VM_READ only."""
import json
import struct
import time
from pathlib import Path
from probe_running_game import Reader, find_game

ROOT = Path(__file__).resolve().parents[1]


def main():
    game = find_game()
    if not game:
        raise RuntimeError('No running game')
    frames = []
    for index in range(150):
        r = Reader(*game[:3])
        frame = {'sample': index, 'time': time.time()}
        try:
            world = r.ptr(game[1] + 0x6c2d9f0)
            user = r.ptr(r.ptr(world + 0x30) + 0x58)
            actor = r.ptr(user + 0xd8)
            table = r.ptr(actor + 0x68)
            component = r.ptr(table + 0x98)
            if r.rtti(component)['type'] != '.?AVClientInteractionActorComponent@pa@@':
                raise ValueError('Unexpected component')
            frame.update(actor=hex(actor), interaction=hex(component), fields=[])
            frame['raw'] = b''.join(r.read(component + off, 512) for off in (0, 512)).hex()
            data = bytes.fromhex(frame['raw'])
            for off in range(0x10, 1024, 8):
                ptr = struct.unpack_from('<Q', data, off)[0]
                if not 0x10000 <= ptr < 0x800000000000:
                    continue
                try:
                    block = r.read(ptr, 64)
                    item = {'offset': hex(off), 'pointer': hex(ptr), 'raw': block.hex()}
                    try:
                        item['rtti'] = r.rtti(ptr)
                    except (OSError, ValueError, UnicodeError):
                        pass
                    frame['fields'].append(item)
                except (OSError, ValueError):
                    pass
            frame['stable'] = r.ptr(user + 0xd8) == actor and r.ptr(table + 0x98) == component
        except (OSError, ValueError) as exc:
            frame['error'] = str(exc)
        finally:
            r.close()
        frames.append(frame)
        time.sleep(.2)
    out = ROOT / 'research/campfire-update' / f'interaction-{time.time_ns()}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'pid': game[0], 'frames': frames}, indent=2), encoding='utf8')
    print(json.dumps({'output': str(out), 'frames': len(frames), 'distinct': len({f.get('raw') for f in frames}), 'errors': sum('error' in f for f in frames)}))


if __name__ == '__main__':
    main()
