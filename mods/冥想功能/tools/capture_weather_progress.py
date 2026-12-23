"""Bounded read-only weather/day-clock observation; no input or game calls."""
import argparse
import ctypes as c
import json
import math
import struct
import time
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT
from measure_day_clock import internal_ms, display_ms

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--seconds',type=int,default=180)
p.add_argument('--rain-item',action='store_true',help='Also read native weather-buff target; no Space early stop')
p.add_argument('--environment',action='store_true',help='Also read verified environment, wind and shallow-water clocks')
args=p.parse_args()
if not 1<=args.seconds<=300:raise ValueError('1..300 seconds required')
game,_=open_session()
u=c.WinDLL('user32');u.GetForegroundWindow.restype=c.c_void_p
u.GetWindowThreadProcessId.argtypes=[c.c_void_p,c.POINTER(c.c_ulong)]
path=ROOT/'research/runtime_observations'/('weather_progress_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
start=time.perf_counter();errors=0;held_start=None;release=None
with path.open('x',encoding='utf-8') as f:
    f.write(json.dumps({'header':True,'pid':game[0],'read_only':True,'seconds_limit':args.seconds})+'\n')
    print('CAPTURE_STARTED '+str(path),flush=True)
    for i in range(args.seconds*5+1):
        r=Reader(*game[:3]);row={'t':time.perf_counter()-start}
        try:
            base=game[1];engine=r.ptr(base+0x6b4ef30);env=r.ptr(engine+0x68);manager=r.ptr(env+0xee0)
            if r.ptr(manager)!=base+0x5c31da8 or r.ptr(manager+0xe8)!=env:raise ValueError('Weather owner changed')
            if args.environment:
                if r.ptr(engine)!=base+0x5c32348 or r.ptr(env)!=base+0x5c01a20:raise ValueError('Environment type changed')
                clocks={name:struct.unpack('<f',r.read(at,4))[0] for name,at in (
                    ('environment',env+0x248),('original_time',env+0x254),
                    ('wind_phase',env+0x3c0),('shallow_water',base+0x6c908c0))}
                if not all(math.isfinite(v) for v in clocks.values()):raise ValueError('Invalid environment clock')
                row['environment_clocks']=clocks
            group=r.ptr(manager+0x60);constant=r.ptr(group+0x18)-0x28;nosave=r.ptr(group+0x20)-0x28
            if r.ptr(constant)!=base+0x5bc7d98 or r.ptr(nosave)!=base+0x5bc9900:raise ValueError('Weather parameter type changed')
            phase=struct.unpack('<f',r.read(manager+0x138,4))[0]
            # Read only fields with verified floating-point accesses. The old
            # 36-float span also included flags; preserve that span as raw bytes.
            raw_parameters=r.read(constant+0x148,144)
            offsets=(0x154,0x158,0x15c,0x160,0x164,0x168,0x16c,0x170,0x174,0x178,0x180,0x188,0x18c,0x194)
            parameters={hex(o):struct.unpack_from('<f',raw_parameters,o-0x148)[0] for o in offsets}
            cloud_xy=struct.unpack('<2f',r.read(manager+0x124,8))
            cloud={name:struct.unpack('<f',r.read(nosave+o,4))[0] for name,o in (('base_density',0xd0),('alpha',0xd8),('scroll_multiplier',0xdc))}
            if args.rain_item:
                link=r.ptr(manager+0x90);component=r.ptr(link+0x70)-0x28;target=r.ptr(component+0x40)-0x28
                if r.ptr(component)!=base+0x5bc58f0 or r.ptr(target)!=base+0x5bc7d98:raise ValueError('Rain target type changed')
                humidity=struct.unpack('<f',r.read(target+0x154,4))[0]
                if not math.isfinite(humidity):raise ValueError('Invalid rain humidity')
                if r.ptr(manager+0x90)!=link or r.ptr(link+0x70)!=component+0x28 or r.ptr(component+0x40)!=target+0x28:raise ValueError('Rain target changed')
                row.update(rain_target=hex(target),rain_target_humidity=humidity)
            if not all(math.isfinite(v) for v in (*parameters.values(),*cloud_xy,*cloud.values(),phase)):raise ValueError('Nonfinite weather parameters')
            raw=r.read(base+0x6931d48,32);us,origin=struct.unpack('<QQ',r.read(base+0x6b4ee00,16))
            offset=struct.unpack('<q',r.read(base+0x6c29a08,8))[0]
            stamp=struct.unpack_from('<Q',raw,24)[0];rate=struct.unpack_from('<H',raw,22)[0];now=us//1000+origin+offset
            if not origin or now<stamp or now-stamp>86400000 or not 0<rate<=100:raise ValueError('Invalid day clock')
            pid=c.c_ulong();u.GetWindowThreadProcessId(u.GetForegroundWindow(),c.byref(pid))
            held=bool(u.GetAsyncKeyState(32)&0x8000) and pid.value==game[0]
            if r.ptr(engine+0x68)!=env or r.ptr(env+0xee0)!=manager or r.ptr(manager+0x60)!=group or r.ptr(group+0x18)!=constant+0x28 or r.ptr(group+0x20)!=nosave+0x28:raise ValueError('Weather owner unstable')
            row.update(display_ms=display_ms(internal_ms(raw)+(now-stamp)*rate),rate=rate,space=held,
                       phase=phase,manual=r.read(manager+0x31,1)[0],manager=hex(manager),constant=hex(constant),
                       parameters=parameters,raw_parameters_148=raw_parameters.hex(),cloud_offset_xy=cloud_xy,cloud=cloud,
                       qpc_import=hex(r.ptr(base+0x50db4d0)))
            if held:
                release=None
                if held_start is None:held_start=row['t']
            if not held and held_start is not None:
                if row['t']-held_start>=11:release=row['t'] if release is None else release
                else:held_start=None
        except (ValueError,OSError) as e:row['error']=str(e);errors+=1
        finally:r.close()
        f.write(json.dumps(row)+'\n');f.flush()
        if errors>=3 or not args.rain_item and release is not None and row['t']-release>=4:break
        if i and i%100==0:print(json.dumps({'elapsed':row['t'],'errors':errors,'held_start':held_start}),flush=True)
        time.sleep(max(0,start+(i+1)*.2-time.perf_counter()))
print(json.dumps({'output':str(path),'errors':errors,'release':release}),flush=True)
