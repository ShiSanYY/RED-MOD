"""Read only named cloud fields verified by property setters in the pinned EXE."""
import json
import struct
from datetime import datetime,timezone
from probe_playback_clock import open_session
from probe_running_game import Reader,ROOT
game,_=open_session();r=Reader(*game[:3]);links=[]
def ptr(a):
    v=r.ptr(a);links.append((a,v));return v
def f(a):return struct.unpack('<f',r.read(a,4))[0]
try:
    b=game[1];e=ptr(b+0x6b4ef30);env=ptr(e+0x68);p=ptr(env+0xee0)
    if ptr(p)!=b+0x5c31da8 or ptr(p+0xe8)!=env:raise ValueError('Weather identity mismatch')
    group=ptr(p+0x60);constant=ptr(group+0x18)-0x28;nosave=ptr(group+0x20)-0x28
    render=ptr(p+0xf0);features=ptr(render+0x5a0);resource=ptr(p+0xd8)
    out={'pid':game[0],'read_only':True,'manager':hex(p),'constant':hex(constant),'nosave':hex(nosave),
         'constant_vtable':hex(ptr(constant)-b),'nosave_vtable':hex(ptr(nosave)-b),
         'manual_weather':r.read(p+0x31,1)[0],'climate_humidity':f(p+0x38),'climate_wind':f(p+0x3c),
         'cloudiness':f(constant+0x158),'cloud_base_density':f(nosave+0xd0),
         'cloud_alpha':f(nosave+0xd8),'cloud_scroll_multiplier':f(nosave+0xdc),
         'render_feature_bytes':{hex(o):r.read(features+o,1)[0] for o in (0x1a,0x26,0x27,0x49,0x1b3,0x1cb)},
         'climate_resource':hex(resource),'climate_resource_data':hex(ptr(resource+0x18)) if resource else None,
         'climate_enabled':r.read(constant+0x150,1)[0],
         'cloud_offset_xy':[f(p+0x124),f(p+0x128)],
         'sampled_climate_1c0':[f(constant+o) for o in range(0x1c0,0x1d4,4)],
         'phase':f(p+0x138),'constant_prefix':r.read(constant,64).hex(),'nosave_prefix':r.read(nosave,64).hex()}
    out['stable']=all(r.ptr(a)==v for a,v in links)
finally:r.close()
path=ROOT/'research/runtime_observations'/('cloud_visibility_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps({'output':str(path),**out},indent=2))
