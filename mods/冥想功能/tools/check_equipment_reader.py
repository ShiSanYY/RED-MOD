"""Use the same C++ model reader as the candidate; VM_READ-only standalone host."""
import argparse,json,subprocess
from datetime import datetime,timezone
from probe_playback_clock import open_session
from probe_running_game import Reader,ROOT
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--lantern',action='store_true',help='Also run the exact candidate light-state reader without writes')
args=parser.parse_args()
game,anchor=open_session();r=Reader(*game[:3])
try:
    world=r.ptr(game[1]+anchor);actors=r.ptr(world+0x30);user=r.ptr(actors+0x58);actor=r.ptr(user+0xd8)
finally:r.close()
host=ROOT/'build/equipment-reader-check'/('lantern_read_only_host.exe' if args.lantern else 'read_only_host.exe')
result=subprocess.run([str(host),str(game[0]),hex(game[1]),hex(actor)],capture_output=True,text=True,timeout=10,cwd=ROOT)
out={'pid':game[0],'exit_code':result.returncode,'output':result.stdout,'error':result.stderr}
path=ROOT/'research/runtime_observations'/('equipment_reader_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps({'path':str(path),**out},indent=2))
raise SystemExit(result.returncode)
