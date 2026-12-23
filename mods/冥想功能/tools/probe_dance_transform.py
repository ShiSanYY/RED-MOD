"""Bounded current-player transform read, following the native 9DC1DA0 source.

Only the identity-parent branch of 38D060 is decoded. No locks, engine methods,
playback requests or writes to the game are performed. Nonidentity parents fail
closed until their native composition path is covered.
"""
import json
import math
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader


def decode(raw, cell_size):
    if len(raw) != 0x78 or not math.isfinite(cell_size) or cell_size <= 0:
        raise ValueError('Invalid transform/coordinate cell size')
    parent = raw[0x38:]
    if (struct.unpack_from('<3f', parent) != (1., 1., 1.)
            or struct.unpack_from('<4f', parent, 0xc) != (0., 0., 0., 1.)
            or struct.unpack_from('<3f', parent, 0x1c) != (0., 0., 0.)
            or struct.unpack_from('<2h', parent, 0x28) != (0, 0)):
        raise ValueError('Nonidentity parent: native composition not reproduced')
    px, py, pz = struct.unpack_from('<3f', raw, 0x1c)
    cell_x, cell_z = struct.unpack_from('<2h', raw, 0x28)
    qx, qy, qz, qw = struct.unpack_from('<4f', raw, 0xc)
    if not all(math.isfinite(v) for v in (px, py, pz, qx, qy, qz, qw)):
        raise ValueError('Nonfinite transform')
    if abs(sum(v*v for v in (qx, qy, qz, qw)) - 1.) > .02:
        raise ValueError('Quaternion outside normalization tolerance')
    angle = math.atan2(2*(qx*qz+qy*qw), 1-2*(qx*qx+qy*qy))
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    return {'position': [f32(px+f32(cell_x*cell_size)), py, f32(pz+f32(cell_z*cell_size))],
            'angle': angle, 'quaternion': [qx, qy, qz, qw],
            'cells': [cell_x, cell_z], 'parent_identity': True}


def observe(game, anchor):
    reader = Reader(*game[:3])
    links = []
    def pointer(address):
        value = reader.ptr(address);links.append((address,value));return value
    try:
        world = pointer(game[1]+anchor)
        actors = pointer(world+0x30)
        user = pointer(actors+0x58)
        actor = pointer(user+0xd8)
        if pointer(actor) != game[1]+0x54748e8:
            raise ValueError('Current character type changed')
        table = pointer(actor+0x68)
        component = pointer(table+0x1a0)
        if pointer(component) != game[1]+0x54ad1c0:
            raise ValueError('Transform component type changed')
        identity = reader.rtti(component)
        actor_id_raw = reader.read(actor+0x60,4)
        raw = reader.read(component+0x98,0x78)
        # RIP targets of 38D0D6/38D108; both are the same float constant.
        cell_size = struct.unpack('<f',reader.read(game[1]+0x5c541d4,4))[0]
        result = decode(raw,cell_size)
        stable = (reader.read(component+0x98,0x78)==raw
                  and reader.read(actor+0x60,4)==actor_id_raw
                  and all(reader.ptr(a)==v for a,v in links))
        return {'pid':game[0], 'actor':hex(actor),
                'actor_id':hex(struct.unpack('<I',actor_id_raw)[0]),
                'component':hex(component), 'component_rtti':identity,
                'raw':raw.hex(),'cell_size':cell_size,**result,
                'links_stable':stable,'bytes_read':reader.bytes_read,
                'function_called':False,'scope':__doc__}
    finally:
        reader.close()


if __name__=='__main__':
    game,anchor=open_session()
    result=observe(game,anchor)
    output=ROOT/'research/runtime_observations'/('dance_transform_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),**result},indent=2))
    if not result['links_stable']:
        raise ValueError('Transform changed during read; discard')
