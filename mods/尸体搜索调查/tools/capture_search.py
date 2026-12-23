"""Bounded read-only action capture for user-operated corpse search, build 2976."""
from pathlib import Path
import sys,json,time,hashlib,struct,argparse,ctypes
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path[:0]=[str(ROOT/'mods/冥想功能/tools'),str(ROOT/'mods/取消收武器警惕状态/tools')]
from probe_running_game import Reader,find_game
from capture_revival_state import frame
from capture_alert import slots

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=int,default=45);a=ap.parse_args()
 if not 1<=a.seconds<=60:raise ValueError('Capture must be 1..60 seconds')
 game=find_game()
 if not game:raise ValueError('Game is not running')
 if hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7':raise ValueError('Wrong build')
 local=json.loads((MOD/'research/chart-layout.json').read_text('utf8'))
 ui=ctypes.WinDLL('user32');ui.GetForegroundWindow.restype=ctypes.c_void_p
 ui.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)]
 ui.GetAsyncKeyState.argtypes=[ctypes.c_int];ui.GetAsyncKeyState.restype=ctypes.c_short
 path=MOD/'research'/('search-live-'+time.strftime('%Y%m%d-%H%M%S')+'.jsonl')
 start=time.monotonic();errors=0;seen={}
 with path.open('x',encoding='utf8') as out:
  out.write(json.dumps({'scope':__doc__,'pid':game[0],'seconds':a.seconds,'process_written':False})+'\n')
  print('CAPTURE_STARTED '+str(path),flush=True)
  for tick in range(a.seconds*10):
   row={'t':time.monotonic()-start};reader=None
   try:
    reader=Reader(*game[:3]);f=frame(reader,game[1],0x6d69190);s=slots(reader,f)
    row.update({'chart':f,'slots':s});fg=ctypes.c_uint32()
    ui.GetWindowThreadProcessId(ui.GetForegroundWindow(),ctypes.byref(fg));row['game_focused']=fg.value==game[0]
    if row['game_focused']:row['buttons']={str(k):bool(ui.GetAsyncKeyState(k)&0x8000) for k in (1,2,32,69,70,82)}
    state_raw=bytes.fromhex(s[0]['state_bytes']);active=struct.unpack_from('<Q',state_raw,0x10)[0]
    active_name=reader.read(reader.ptr(reader.ptr(active+0x18)),128).split(b'\0')[0].decode('ascii')
    graph=struct.unpack_from('<Q',state_raw,0x18)[0];graph_raw=reader.read(graph,276)
    row['active']={'package':hex(active),'name':active_name,'graph':hex(graph),'graph_bytes':graph_raw.hex(),'key':hex(struct.unpack_from('<I',graph_raw,24)[0])}
    if active_name=='upperaction/1_pc/1_phm/basic_upper_interactive':
     raw=bytes.fromhex(s[0]['config_bytes']);clip=struct.unpack_from('<H',raw,144)[0];duration=struct.unpack_from('<f',raw,4)[0]
     ids=[x['index'] for x in local['actions'] if x['clip_index']==clip and abs(x['duration']-duration)<0.00001]
     row['matched_clip_duration_candidates']=ids;label=','.join(map(str,ids));seen[label]=seen.get(label,0)+1
   except (OSError,ValueError,UnicodeError,struct.error) as exc:row['error']=str(exc);errors+=1
   finally:
    if reader:reader.close()
   out.write(json.dumps(row)+'\n');out.flush()
   time.sleep(max(0,start+(tick+1)*.1-time.monotonic()))
 summary={'path':str(path),'pid':game[0],'samples':a.seconds*10,'errors':errors,'action_candidates_counts':seen}
 path.with_suffix('.summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
