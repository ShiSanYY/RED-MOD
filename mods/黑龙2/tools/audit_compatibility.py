from pathlib import Path
import json,hashlib,sys,zipfile,datetime,struct
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(MOD/'tools/dependencies'))
import process_readonly as live
saved=json.loads((MOD/'research/live-2976/22672-SNAPSHOT.json').read_text('utf8'))
native=json.loads((MOD/'research/flight-2976-baseline/NATIVE-AUDIT.json').read_text('utf8'))
new=native['sites'];overlaps=[]
for a in new:
 for b in saved['hooks']:
  start=int(b['rva'],16);length=b.get('covered_bytes',6 if b['mod']=='提灯回腰' else 16)
  if a['rva']<start+length and start<a['rva']+a['covered_bytes']:overlaps.append({'new':a['name'],'existing':b})
assert not overlaps
packages={}
for p in (ROOT/'安装包').glob('*.zip'):
 with zipfile.ZipFile(p) as z:
  for n in z.namelist():
   if n.lower().endswith('.asi'):packages.setdefault(hashlib.sha256(z.read(n)).hexdigest(),[]).append({'zip':p.name,'entry':n})
modules=[]
for row in saved['asi']:modules.append({**row,'matching_current_packages':packages.get(row['sha256'],[])})
pid=live.process_id();assert pid==saved['pid'];running=live.modules(pid);assert all(any(n['name']==r['name'] and n['base']==r['base'] for n in running) for r in saved['asi']);game=next(m for m in running if m['name'].lower()=='crimsondesert.exe')
assert hashlib.sha256(Path(game['path']).read_bytes()).hexdigest()==native['game_sha256']
handle=live.K.OpenProcess(0x10,False,pid);assert handle
observed=[]
try:
 for site in new:
  data=live.read(handle,game['base']+site['rva'],site['audit_bytes'])
  owner=None
  if data[:2]==b'\xff\x25':
   target=struct.unpack_from('<Q',data,6)[0];owner=next((m['name'] for m in running if m['base']<=target<m['base']+m['size']),None)
  if data[:2]==b'\x48\xb8' and data[10:12]==b'\xff\xe0':
   target=struct.unpack_from('<Q',data,2)[0];owner=next((m['name'] for m in running if m['base']<=target<m['base']+m['size']),None)
  observed.append({'name':site['name'],'rva':hex(site['rva']),'covered_bytes':site['covered_bytes'],'type':site['type'],'live':data.hex(),'original':site['original'],'unmodified':data.hex()==site['original'],'jump_owner':owner})
finally:live.K.CloseHandle(handle)
resources=json.loads((MOD/'research/native-2976/RESOURCE-CONFLICTS.json').read_text('utf8'))
report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'game_build':2976,'game_sha256':native['game_sha256'],'pid':pid,'new_sites':observed,'current_loaded_modules':modules,'known_other_hook_entries':saved['hooks'],'known_other_hook_count':len(saved['hooks']),'range_overlaps':overlaps,'resource_audit':resources,'old_HeiLong_must_be_disabled':True,'loading_order':'DMM loads one HeiLong2 only after original resource mount; old HeiLong and original Flight Freedom disabled. Relative order of disjoint known mods is not used by this implementation.','unknown_hook_policy':'reject any unrecognized byte rewrite; no forced hook or shared-entry chain','third_party_internal_hooks_fully_covered':False,'current_other_init_logs_fully_collected':False,'new_mod_loaded_in_game':False,'combination_gameplay_verified':False,'game_source_written':False,'process_written':False}
(MOD/'research/COMPATIBILITY-2976.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({'known_other_hook_count':len(saved['hooks']),'overlaps':len(overlaps),'current_asi':len(modules),'flight_sites':observed},ensure_ascii=False))
