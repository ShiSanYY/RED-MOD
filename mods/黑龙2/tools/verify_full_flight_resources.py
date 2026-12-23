from pathlib import Path
import json,sys,hashlib,zipfile,struct
M=Path(__file__).resolve().parents[1];R=M.parents[1];B=M/'build/full-flight-0.3.6-2976';D=M/'research/full-flight-0.3.6';sys.path.insert(0,str(M/'tools'));import build_assets as old
sha=lambda b:hashlib.sha256(b).hexdigest();a=json.loads((B/'ASSET-BUILD.json').read_text('utf8'));checks=0
for r in a['resources']:
 data=(B/'assets'/r['path']).read_bytes();assert sha(data)==r['sha256'];checks+=1
 assert 'wyvern' not in r['path'] and not r['path'].endswith(('.pac','.pac_xml','.paproj','.xml'))
assert a['count']==27 and not any('skill.staticinfo' in r['path'] or 'upperaction' in r['path'] for r in a['resources'])
native,offset,row=old.keyed('characterinfo',1000799);p='gamedata/binarystaticinfo__/bin/characterinfo.staticinfobody';now=(B/'assets'/p).read_bytes();allowed=set()
for rel,before,after in [(169,3600,1),(177,600,2147483647),(2983,200,1000000000)]:
 assert struct.unpack_from('<q',native,offset+rel)[0]==before and struct.unpack_from('<q',now,offset+rel)[0]==after;allowed.update(range(offset+rel,offset+rel+8));checks+=1
assert len(native)==len(now) and all(x==y or i in allowed for i,(x,y) in enumerate(zip(native,now)));checks+=1
_,rows=old.table('characterinfo')
for key,start,end in rows:
 if key!=1000799:assert native[start:end]==now[start:end];checks+=1
path='actionchart/bin__/loweraction/2_mon/m0004_ride_dragon_lower.paac';native=old.verified_asset(old.ASSETS/path);now=(B/'assets'/path).read_bytes();spec=json.loads((M/'src/speed-both-2976.json').read_text('utf8'));allowed=set()
for action in spec['actions']:
 dragon='/cd_m0004_00_dragon/cd_m0004_00_dragon/' in action['clip']
 for c in action['changes']:
  off=c['offset'];assert native[off:off+4]==bytes.fromhex(c['original']);assert now[off:off+4]==(struct.pack('<f',struct.unpack('<f',bytes.fromhex(c['original']))[0]*2) if dragon else bytes.fromhex(c['original']));checks+=1
  if dragon:allowed.update(range(off,off+4))
assert len(native)==len(now) and all(x==y or i in allowed for i,(x,y) in enumerate(zip(native,now)));checks+=1
# Current delivery resource conflicts, excluding the version being replaced.
overlap=[]
paths={r['path'] for r in a['resources']}
for package in (R/'安装包').glob('*.zip'):
 if package.name.startswith('黑龙2-'):continue
 with zipfile.ZipFile(package) as z:
  if 'Resources/manifest.json' in z.namelist():
   mf=json.loads(z.read('Resources/manifest.json'))
   for r in mf['files']:
    if r['path'] in paths:overlap.append({'package':package.name,'path':r['path']})
assert not overlap
compat=json.loads((M/'research/expanded-0.3.0/COMPATIBILITY.json').read_text('utf8'))
# Same damage entry, removed global entries; no newly occupied hook ranges.
compat['new_version']='0.3.6';compat['global_flight_and_takeoff_sites_restored_with_explicit_user_authorization']=True;compat['new_entry_ranges']=[]
try:
 sys.path.insert(0,str(M/'tools/dependencies'));import process_readonly as live
 pid=live.process_id();modules=live.modules(pid);asi=[{**r,'sha256':sha(Path(r['path']).read_bytes())} for r in modules if r['name'].lower().endswith('.asi')];compat['current_pid']=pid;compat['current_asi']=asi
except Exception as e:compat['current_modules_unavailable']=str(e)
(D/'COMPATIBILITY.json').write_text(json.dumps(compat,ensure_ascii=False,indent=2),'utf8')
(B/'RESOURCE-VERIFICATION.json').write_text(json.dumps({'passed':True,'checks':checks,'all_other_character_rows_native':True,'all_Wyvern_and_unselected_animation_bytes_native':True,'only_27_Deepstar_resources':True,'resource_overlaps':overlap,'current_combination_new_binary_pending':True},indent=2),'utf8');print(json.dumps({'checks':checks,'overlap':overlap}))
