from pathlib import Path
import sys,json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];R=M.parents[1];D=M/'research/full-flight-0.3.6';sys.path.insert(0,str(M/'tools/dependencies'));import process_readonly as p
native=json.loads((M/'research/flight-2976-baseline/NATIVE-AUDIT.json').read_text('utf8'));sites=native['sites'];overlaps=[]
for s in sites:
 for old in native['checked_existing_hooks']:
  lo=int(old['rva'],16);size=old['covered_bytes']
  if s['rva']<lo+size and lo<s['rva']+s['covered_bytes']:overlaps.append({'site':s['name'],'old':old})
assert not overlaps
pid=p.process_id();mods=p.modules(pid);base=next(r['base'] for r in mods if r['name'].lower()=='crimsondesert.exe');h=p.K.OpenProcess(0x10,False,pid);observed=[]
try:
 for s in sites:
  data=p.read(h,base+s['rva'],s['audit_bytes']);assert data.hex()==s['original'],s['name']+' entry already changed; cannot assume native';observed.append({'name':s['name'],'rva':hex(s['rva']),'covered_bytes':s['covered_bytes'],'type':s['type'],'original':s['original'],'live':data.hex(),'unmodified':True})
finally:p.K.CloseHandle(h)
packages={}
for zpath in (R/'安装包').glob('*.zip'):
 with zipfile.ZipFile(zpath) as z:
  for n in z.namelist():
   if n.lower().endswith('.asi'):packages.setdefault(hashlib.sha256(z.read(n)).hexdigest(),[]).append({'package':zpath.name,'entry':n})
loaded=[]
for r in mods:
 if r['name'].lower().endswith('.asi'):
  digest=hashlib.sha256(Path(r['path']).read_bytes()).hexdigest();loaded.append({**r,'sha256':digest,'current_packages':packages.get(digest,[])})
report={'game_build':2976,'pid':pid,'restored_entries':observed,'known_other_entries_checked':len(native['checked_existing_hooks']),'known_overlaps':overlaps,'current_asi':loaded,'preexisting_damage_entry':'same accepted +0x17ae080 / 15 bytes; old HeiLong2 must be disabled and normal restart before new load','no_scoped_prototype_hooks_used':True,'required_loading':'disable old HeiLong2/HeiLong/standalone flight; new package once; normal game restart','third_party_internal_hooks_fully_covered':False,'game_new_combination_verified':False,'game_process_written':False}
(D/'COMPATIBILITY-LIVE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(json.dumps({'pid':pid,'original_restored_entries':len(observed),'known_overlaps':overlaps,'asi':len(loaded)}))
