"""Read-only bounded native weather roots; no game calls or memory writes."""
import json
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT

game, anchor = open_session()
r = Reader(*game[:3]); links = []
out = {'pid':game[0], 'read_only':True}
def ptr(at):
    value=r.ptr(at);links.append((at,value));return value
def record(label, at, size):
    out[label]={'address':hex(at)}
    try:
        out[label]['raw']=r.read(at,size).hex()
        out[label]['vtable_rva']=hex(r.ptr(at)-game[1])
        try:out[label]['type']=r.rtti(at)
        except (OSError,ValueError,UnicodeError):pass
    except (OSError,ValueError) as e:out[label]['error']=str(e)
try:
    world=ptr(game[1]+anchor)
    initializer=ptr(world+0x10);application=ptr(initializer+8);record('application',application,40)
    if ptr(application+0x78)!=world:raise ValueError('Application world owner mismatch')
    server=ptr(application+0x138);record('server',server,80)
    if server>=0x10000:
        weather=ptr(server+8);record('weather',weather,80)
    engine=ptr(game[1]+0x6b4ef30);record('engine',engine,112)
    if ptr(application+0x18)!=engine:raise ValueError('Application engine owner mismatch')
    environment=ptr(engine+0x68);record('environment',environment,32)
    settings=ptr(environment+0xee0);record('settings',settings,64)
    out['stable']=all(r.ptr(a)==v for a,v in links)
finally:r.close()
path=ROOT/'research/runtime_observations'/('weather_roots_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({'output':str(path),**out},indent=2))
