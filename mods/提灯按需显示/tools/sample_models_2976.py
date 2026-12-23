"""Read-only sample of the three lantern model records during a user gesture."""

from pathlib import Path
import hashlib
import json
import struct
import sys
import time


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game

EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
NAMES = {'CD_Lantern', 'CD_Lantern_Ring', 'CD_Wagon_Lantern_Ring'}


def read_name(r, base, key):
    pool = r.ptr(base + 0x6c8cce8)
    count = struct.unpack('<I', r.read(pool + 0x54, 4))[0]
    if not 0 < count < 0x30000 or key >= count:
        raise ValueError('Invalid string key')
    rows = r.ptr(pool + 0x58)
    chars = r.ptr(rows + key * 16)
    length = struct.unpack('<H', r.read(rows + key * 16 + 12, 2))[0]
    if not 0 < length < 64:
        raise ValueError('Invalid string length')
    data = r.read(chars, length + 1)
    if data[-1]:
        raise ValueError('Unterminated string')
    return data[:-1].decode('ascii')


def weak(r, ref):
    sub = r.ptr(ref + 8)
    if not 0x10028 < sub < 0x800000000000 or r.read(sub + 0x15, 1) != b'\0':
        raise ValueError('Expired weak reference')
    return sub - 0x28


def sample(r, base):
    world = r.ptr(base + 0x6d69190)
    actors = r.ptr(world + 0x30)
    user = r.ptr(actors + 0x58)
    actor = r.ptr(user + 0xd8)
    table = r.ptr(actor + 0x68)
    control = r.ptr(table + 0x40)
    member = r.ptr(control + 0x130)
    owner = r.ptr(member)
    state = r.ptr(owner + 8) - 0x28
    mapping = r.ptr(state + 0xa0)
    rows = r.ptr(mapping + 0x58)
    count = struct.unpack('<I', r.read(mapping + 0x60, 4))[0]
    if not 0 < count <= 64:
        raise ValueError('Invalid model row count')
    models = []
    for i in range(count):
        key, _, record = struct.unpack('<IIQ', r.read(rows + 16 * i, 16))
        label = read_name(r, base, key)
        if label not in NAMES:
            continue
        component = weak(r, r.ptr(record + 0x28))
        entity = weak(r, r.ptr(component + 0x60))
        socket, pivot = struct.unpack('<II', r.read(entity + 0x258, 8))
        alpha = struct.unpack('<f', r.read(component + 0xf4, 4))[0]
        models.append({'name': label, 'socket': read_name(r, base, socket),
                       'pivot': read_name(r, base, pivot), 'alpha': alpha,
                       'enabled': r.read(component + 0x58, 1)[0],
                       'component': hex(component), 'entity': hex(entity)})
    if r.ptr(user + 0xd8) != actor or r.ptr(state + 0xa0) != mapping:
        raise ValueError('Model owner changed during sample')
    return models


def main():
    game = find_game()
    if not game:
        raise RuntimeError('Game not running')
    pid, base, _, path = game
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == EXPECTED
    frames = []
    for _ in range(80):
        r = Reader(pid, base, 0)
        try:
            try:
                frames.append({'elapsed_ms': len(frames) * 125, 'models': sample(r, base)})
            except (OSError, ValueError, UnicodeError) as exc:
                frames.append({'elapsed_ms': len(frames) * 125, 'error': str(exc)})
        finally:
            r.close()
        time.sleep(.125)
    out = MOD / 'research/update-2976/LIVE-MODEL-TRANSITION.json'
    out.write_text(json.dumps({'pid': pid, 'access': 'PROCESS_VM_READ only',
                               'game_files_written': False, 'frames': frames},
                              ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    variants = {}
    for frame in frames:
        for model in frame.get('models', []):
            key = (model['name'], model['socket'], model['pivot'], model['enabled'], model['alpha'])
            variants[str(key)] = variants.get(str(key), 0) + 1
    print(json.dumps({'pid': pid, 'frames': len(frames), 'variants': variants,
                      'errors': sum('error' in frame for frame in frames)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
