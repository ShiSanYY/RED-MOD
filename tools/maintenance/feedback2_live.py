"""Bounded matching-PDB state sampling; process VM_READ only."""
from diagnose_2944_failures import *
import time, argparse, struct
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--seconds",type=int,default=30);ap.add_argument("--tag",default="sample");args=ap.parse_args();assert 1<=args.seconds<=45 and args.tag.replace("-", "").isalnum()
 g=find_game();assert g
 mods=audit.modules(g[0]);r=Reader(*g[:3]);rows=[];sites=[]
 specs=[('冥想功能','MingXiang',['initialization_result','log_file','environment_speed_stats','npc_calls','npc_scaled','npc_refused','world_weather_factor','npc_last_actor','command','matching_jobs','native_jobs']),('提灯按需显示','TiDengYinCang',['hidden_frames','raised_frames','unavailable_frames','last_pose','status','failed']),('马上武器安放','MaShangWuQiAnFang',['settings','bone_follower'])]
 try:
  for folder,stem,names in specs:
   module=next(v for v in mods if v['name']==stem+'.asi');b=ROOT/'mods'/folder/'build/game-2944';p=b/(stem+'.asi')
   assert sha(p.read_bytes())==sha(Path(module['path']).read_bytes())
   pe=pefile.PE(str(p),fast_load=True)
   for s in symbols(b/(stem+'.pdb')):
    if s['name'].split('::')[-1] in names:sites.append((folder,s['name'],module['base']+pe.sections[s['section']-1].VirtualAddress+s['offset']))
  save(OUT/'feedback-2/LIVE-START.json',{'pid':g[0],'modules':mods,'matched_symbols':sites,'read_only':True})
  for i in range(args.seconds):
   sample={'t':time.time(),'values':[]}
   for folder,name,at in sites:
    size=168 if 'environment_speed_stats' in name else 112 if any(s in name for s in ['bone_follower','settings']) else 8
    data=r.read(at,size);value={'mod':folder,'name':name,'raw':data.hex()}
    if 'environment_speed_stats' in name:value['decoded']=[dict(zip(['calls','scaled','refused','eligible','delta_refused','extra_seconds','last_delta'],struct.unpack_from('<QQQQQdf',data,j*56))) for j in range(3)]
    sample['values'].append(value)
   try:
    engine=r.ptr(g[1]+0x6c8cea8);env=r.ptr(engine+0x60)
    sample['environment']={'engine':hex(engine),'env':hex(env),'engine_vt':hex(r.ptr(engine)-g[1]),'env_vt':hex(r.ptr(env)-g[1]),'clocks':r.read(env+0x248,32).hex()}
   except (OSError,ValueError):pass
   rows.append(sample);time.sleep(1)
 finally:r.close()
 destination=OUT/'feedback-2'/f'LIVE-{g[0]}-{args.tag}-{time.time_ns()}.json'
 save(destination,{'pid':g[0],'modules':mods,'samples':rows,'read_only':True});print(destination)
 print('Saved',len(rows),'read-only samples for PID',g[0])
 for v in rows[-1]['values']:print(v['mod'],v['name'],v['raw'][:64])
if __name__=='__main__':main()
