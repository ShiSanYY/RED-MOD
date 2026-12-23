"""Reapply the delivered two-action edits to 2944 native charts; no deployment."""
from pathlib import Path
import sys,importlib.util,json,struct,hashlib
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1]
sys.path.insert(0,str(ROOT/'tools/maintenance'))
from resources_2944 import VAULT,GAME,parse_pamt,decrypt,lz4_decompress
spec=importlib.util.spec_from_file_location('handoff',M/'tools/build_handoff_resources_022.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
layout=ref.layout;sha=lambda b:hashlib.sha256(b).hexdigest()
OUT=M/'build/update-2944/Resources';RESEARCH=M/'research/update-2944'
def main():
 rows=[];checks=[]
 for name,index,action,newtime,oldtime,active,disabled,donor,donorindex in [
  ('ride_weapon_twohandsword_upper',2,'out',0.,.7666667103767395,0x270,0x2a0,'ride_weapon_upper',23),
  ('ride_upper',58,'in',1.100000023841858,1.6666667461395264,0x9b4,0x190,'ride_upper',55)]:
  path=f'actionchart/bin__/upperaction/1_pc/1_phm/{name}.paac';source=RESEARCH/'assets/0010'/path;data=source.read_bytes()
  a,t,b,*tail=layout.read_layout(data)
  old=next((M/'research/extracted').rglob(name+'.paac')).read_bytes();oa,ot,ob,*_=layout.read_layout(old)
  assert a[index]==oa[index]
  for event in a[index].events:
   pos=event.word_offset*4;assert bytes(b[pos:pos+48])==bytes(ob[pos:pos+48])
  assert bytes(b[active:active+48])==bytes(ob[active:active+48]) and bytes(b[disabled:disabled+48])==bytes(ob[disabled:disabled+48])
  clip=f'1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_{action}_00.paa'
  updated,_=ref.patch(data,index,clip,newtime,oldtime,active,disabled)
  donor_data=next((RESEARCH/'assets').rglob(donor+'.paac')).read_bytes();da,dt,*_=layout.read_layout(donor_data)
  assert '_swd_' in dt[1][da[donorindex].clip_index];duration=da[donorindex].duration
  reader=layout.Reader(updated);reader.value('I');header=None
  for i in range(len(a)):
   at=reader.pos;h=reader.take(156);reader.take(struct.unpack_from('<I',h,140)[0]);reader.array(1);reader.array(2);reader.timed();assert reader.value('B')==0
   if i==index:header=at
  updated=bytearray(updated);struct.pack_into('<f',updated,header+4,duration)
  ua,_,ub,*_=layout.read_layout(updated)
  for event,off in zip(ua[index].events,ref.event_offsets(updated)[index]):
   if event.begin>=duration:
    assert struct.unpack_from('<H',ub,event.word_offset*4)[0]==65 and event.end==-1
    struct.pack_into('<f',updated,off,duration-1/30)
  na,nt,nb,*ntail=layout.read_layout(updated)
  assert a[:index]==na[:index] and a[index+1:]==na[index+1:] and t==nt and bytes(b)==bytes(nb) and tail==ntail
  assert all(0<=e.begin<duration for e in na[index].events)
  dest=OUT/'files'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(updated)
  rows.append({'path':path,'package_group':'0010','format':'paac','size':len(updated),'sha256':sha(updated)})
  checks.append({'path':path,'target_action':index,'original_sha256':sha(data),'patched_sha256':sha(updated),'all_other_actions_and_shared_tables_unchanged':True})
 group='0009';idx=VAULT/'files'/group/'0.pamt';manifest=json.loads((VAULT/'manifest.json').read_text('utf8'))
 assert sha(idx.read_bytes())==next(x['sha256'] for x in manifest['files'] if x['rel']=='0009/0.pamt')
 wanted={f'character/motion/1_pc/1_phm/00_riding/cd_prh_{weapon}_01_01_nor_std_weapon_{action}_00.paa' for weapon in ('swd','lswd') for action in ('in','out')}
 entries={e.path:e for e in parse_pamt(idx,GAME/group) if e.path in wanted};assert set(entries)==wanted
 decoded={}
 for path,e in entries.items():
  archive=VAULT/'files'/group/Path(e.paz_file).name
  if not archive.exists():archive=Path(e.paz_file)
  with archive.open('rb') as f:f.seek(e.offset);data=f.read(e.comp_size)
  assert len(data)==e.comp_size and max(e.comp_size,e.orig_size)<2*1024*1024
  if e.flags>>20==3:data=decrypt(data,Path(path).name)
  else:assert e.flags>>20==0
  if e.comp_size!=e.orig_size:
   assert (e.flags>>16)&15==2;data=lz4_decompress(data,e.orig_size)
  assert len(data)==e.orig_size;decoded[path]=data
  dest=RESEARCH/'assets'/group/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 for action in ('in','out'):
  path=f'character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_{action}_00.paa';donor=path.replace('cd_prh_lswd_','cd_prh_swd_');data=decoded[donor]
  assert decoded[path][:14]==data[:14] and data[:4]==b'PAR '
  dest=OUT/'files'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
  rows.append({'path':path,'package_group':'0009','format':'paa','size':len(data),'sha256':sha(data)})
  checks.append({'path':path,'donor':donor,'donor_sha256':sha(data),'target_native_sha256':sha(decoded[path])})
 manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert','name':'马上武器安放-骑乘腰间拔收','version':'0.2.16','description':'2944原版资源重新适配；配套ASI尚未完成，勿单独部署。','files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],'game_build':'1.0.0.2944','file_count':len(rows),'files':rows}
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 (RESEARCH/'RESOURCE-REBASE.json').write_text(json.dumps({'checks':checks,'runtime_ready':False,'gameplay_verified':False,'game_files_written':False},ensure_ascii=False,indent=2),encoding='utf8')
 print('PASS: two current native charts rebased; unrelated actions preserved; two current native donor clips copied. Runtime pending.')
if __name__=='__main__':main()
