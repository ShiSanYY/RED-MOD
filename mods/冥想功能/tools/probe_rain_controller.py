"""Bounded read-only chain used by native ChangeWeatherBuffProcessor."""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT

game, anchor = open_session()
r = Reader(*game[:3]); links = []
out = {'pid': game[0], 'read_only': True, 'game_calls': False}
def ptr(at):
    value = r.ptr(at); links.append((at, value)); return value
try:
    base = game[1]; world = ptr(base + 0x6c29760)
    if anchor != 0x6c29760: raise ValueError('World anchor changed')
    owner = ptr(world + 0xe0); vt = ptr(owner)
    try: owner_type = r.rtti(owner)
    except (OSError, ValueError, UnicodeError): owner_type = None
    out.update(world=hex(world), owner=hex(owner), owner_type=owner_type,
               owner_vtable=hex(vt-base), getter_168=hex(ptr(vt+0x168)-base),
               owner_prefix=r.read(owner, 256).hex())
    manager = ptr(owner + 0xee0); manager_vt = ptr(manager)
    if manager_vt != base + 0x5c31da8: raise ValueError('Weather manager changed')
    rain_vt = ptr(manager + 0x28)
    out.update(manager=hex(manager), rain_vtable=hex(rain_vt-base),
               rain_setter=hex(ptr(rain_vt+8)-base), manager_prefix=r.read(manager, 80).hex())
    link = ptr(manager + 0x90); component = ptr(link + 0x70) - 0x28
    constant_sub = ptr(component + 0x40); constant = constant_sub - 0x28
    out.update(target_link=hex(link), target_component=hex(component),
               target_vtable=hex(ptr(component)-base), target_constant=hex(constant),
               target_constant_vtable=hex(ptr(constant)-base),
               target_humidity=struct.unpack('<f',r.read(constant+0x154,4))[0])
    out['stable'] = all(r.ptr(a) == v for a,v in links)
finally:
    r.close()
path = ROOT/'research/runtime_observations'/('rain_controller_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out, indent=2), encoding='utf-8')
print(json.dumps({'output':str(path), **out}, indent=2))
