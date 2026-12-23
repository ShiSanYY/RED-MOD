"""Read-only 120s recording of game clock and user Space press, no input sent."""
import ctypes as c
import json
import struct
import time
from datetime import datetime, timezone
from measure_day_clock import internal_ms, display_ms
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader

game, anchor = open_session()
path = ROOT/'research/runtime_observations'/('day_target_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
u=c.WinDLL('user32');u.GetForegroundWindow.restype=c.c_void_p
u.GetWindowThreadProcessId.argtypes=[c.c_void_p,c.POINTER(c.c_ulong)]
start=time.perf_counter();held_since=None;release_at=None;errors=0
with path.open('x',encoding='utf-8') as f:
    f.write(json.dumps({'header':True,'pid':game[0],'read_only':True})+'\n')
    print('CAPTURE_STARTED '+str(path),flush=True)
    for i in range(2401):
        r=Reader(*game[:3]);row={'t':time.perf_counter()-start}
        try:
            raw=r.read(game[1]+0x6931d48,32);us,origin=struct.unpack('<QQ',r.read(game[1]+0x6b4ee00,16))
            offset=struct.unpack('<q',r.read(game[1]+0x6c29a08,8))[0]
            stamp=struct.unpack_from('<Q',raw,24)[0];rate=struct.unpack_from('<H',raw,22)[0]
            now=us//1000+origin+offset
            if not origin or now<stamp or now-stamp>86400000 or not 0<rate<=100:raise ValueError('Invalid clock')
            value=internal_ms(raw)+(now-stamp)*rate
            pid=c.c_ulong();u.GetWindowThreadProcessId(u.GetForegroundWindow(),c.byref(pid))
            held=bool(u.GetAsyncKeyState(32)&0x8000) and pid.value==game[0]
            row.update(internal_ms=value,display_ms=display_ms(value),space=held,foreground=pid.value==game[0],rate=rate)
            if held and held_since is None:held_since=row['t']
            if not held and held_since is not None and release_at is None:
                if row['t']-held_since>=11:release_at=row['t']
                else:held_since=None
        except (OSError,ValueError) as e:
            row['error']=str(e);errors+=1
        finally:r.close()
        f.write(json.dumps(row)+'\n');f.flush()
        if errors>=3 or release_at is not None and row['t']-release_at>=3:break
        if i and i%400==0:print(json.dumps({'elapsed':row['t'],'held_since':held_since,'errors':errors}),flush=True)
        time.sleep(max(0,start+(i+1)*.05-time.perf_counter()))
print(json.dumps({'output':str(path),'errors':errors,'release_at':release_at}),flush=True)
