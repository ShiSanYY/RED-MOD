"""Read capped 0.2.4 per-frame diagnostic records; no game access."""
from pathlib import Path
import argparse,struct,json
p=argparse.ArgumentParser();p.add_argument('path',type=Path);a=p.parse_args()
data=a.path.read_bytes();assert len(data)<=300000*96
complete=len(data)//96;rows=list(struct.iter_unpack('<12Q',data[:complete*96]));changes=[];last=None;gaps=0;counts={}
for i,r in enumerate(rows):
 tick,frame,result,stage,entity,sockets,inherit,x,y,z,pose,bone=r
 key=(result,stage,sockets,inherit,pose);counts[str((result,stage))]=counts.get(str((result,stage)),0)+1
 if last is not None and frame!=rows[i-1][1]+1:gaps+=1
 if key!=last:
  changes.append({'frame':frame,'tick_ms':tick,'result':result,'stage':stage,'entity':hex(entity),
   'socket_keys':[sockets&0xffffffff,sockets>>32],'inherit':[(inherit>>n)&255 for n in (0,8,16)],
   'local_position':[struct.unpack('<f',struct.pack('<I',v))[0] for v in (x,y,z)],'pose':pose,'bone_frames':bone})
 last=key
out={'records':complete,'incomplete_tail_bytes':len(data)%96,'frame_gaps':gaps,'at_cap':complete==300000,'result_stage_counts':counts,'changes':changes,
 'stage_legend':{'1':'player/riding eligibility','2':'horse registry/type','3':'horse root/parent chain','4':'equipment map','10/11':'sword/scabbard identity, inherit, local reset','20/21':'socket names/pose','30':'torn identity check','40':'native horse world lookup','50':'placement failure'},
 'result_legend':{'0':'snapshot rejected','1':'sheathed placement','2':'drawn placement','3':'horse world rejected','4':'placement failed'},'render_frame_coverage':False}
dest=a.path.with_suffix('.summary.json');dest.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in out.items() if k!='changes'},ensure_ascii=False));print(dest)
