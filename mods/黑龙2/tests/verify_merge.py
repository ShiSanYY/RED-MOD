"""Independent merge acceptance gates and current delivery conflict scan."""
from pathlib import Path
import sys,json,hashlib,struct,zipfile,subprocess,os,re,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/merge-0.2.0-2976'
sys.path.insert(0,str(MOD/'tools'));import build_merge as b
checks=[]
def check(n,c):
 if not c:raise AssertionError(n)
 checks.append(n)
def refuse(n,fn):
 try:fn()
 except (ValueError,struct.error,IndexError):checks.append(n);return
 raise AssertionError('not refused: '+n)
def sha(v):return hashlib.sha256(v).hexdigest()

def main():
 # A missing archive directory proves normal rebuild inputs are owned locally.
 b.OLD=MOD/'build/intentionally-unavailable-archive';b.main()
 report=json.loads((OUT/'BUILD.json').read_text('utf8'));manifest=json.loads((MOD/'src/LEGACY-MANIFEST.json').read_text('utf8'))
 paths={x['path'] for x in report['resources']};check('one unique entry for all 78 resource paths',len(paths)==len(report['resources'])==78)
 for row in report['resources']:check('digest '+row['path'],sha((OUT/'assets'/row['path']).read_bytes())==row['sha256'])
 native=(MOD/'research/merge-0.2.0/native-upper.paac').read_bytes();relative='0010/actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac';legacy=(MOD/'src/legacy-resources'/relative).read_bytes();fixed=(OUT/'assets'/relative.split('/',1)[1]).read_bytes();new,edits=b.fix_chart(native,legacy)
 check('fixed chart exactly matches native except guide text',new==fixed and fixed==native.replace(b'\x19keyguide_wyvern_windball\0',b'\x12keyguide_fireball\0'))
 check('two original Dragon gates restored',len(edits)==2)
 for index in [5,18]:
  parsed,reader,arrays,inputs=b.inspect(fixed);check('restored conditional direct '+str(index),struct.unpack_from('<H',fixed,inputs[1]+index*28+12)[0]==4)
 for n,source in [('modified native hash',bytes([native[0]^1])+native[1:]),('truncated native',native[:-1])]:refuse(n,lambda s=source:b.fix_chart(s,legacy))
 bad=bytearray(legacy);bad[54909]=2;refuse('unexpected legacy redirect',lambda:b.fix_chart(native,bytes(bad)))
 check('all native action records and event definitions unchanged',b.inspect(native)[0][0]==b.inspect(fixed)[0][0] and b.inspect(native)[0][2:]==b.inspect(fixed)[0][2:])
 texture_targets={x['path'] for x in report['resources'] if x['path'].endswith('.dds')}
 check('all 69 source textures retained',len(texture_targets)==69)
 for path in texture_targets:
  data=(OUT/'assets'/path).read_bytes();check('DDS header '+path,data[:4]==b'DDS ' and struct.unpack_from('<I',data,4)[0]==124 and struct.unpack_from('<I',data,76)[0]==32)
 prop=next((OUT/'assets/character/modelproperty').rglob('*.pac_xml')).read_bytes();ET.fromstring(b'<Root>'+prop+b'</Root>')
 refs=set(x.decode() for x in re.findall(rb'_path="(character/texture/[^"]+\.dds)"',prop))
 from pamt_readonly import parse_pamt
 game=Path('E:/Steam/steamapps/common/Crimson Desert');native_refs=refs-texture_targets;catalog={e.path:e for e in parse_pamt(game/'0009/0.pamt',game/'0009')}
 check('model textures resolve to delivered or native assets',all(p in catalog for p in native_refs))
 (MOD/'research/merge-0.2.0/NATIVE-TEXTURE-DEPENDENCIES.json').write_text(json.dumps({'original_game_textures_retained':[{'path':p,'stored_size':catalog[p].comp_size,'size':catalog[p].orig_size,'paz_file':catalog[p].paz_file,'offset':catalog[p].offset} for p in sorted(native_refs)],'native_pamt_sha256':sha((game/'0009/0.pamt').read_bytes())},ensure_ascii=False,indent=2),'utf8')
 engine=json.loads((MOD/'build/heilong2-0.1.0-2976/BUILD.json').read_text('utf8'));check('one unchanged flight engine ASI',sha((MOD/'build/heilong2-0.1.0-2976/HeiLong2.asi').read_bytes())==engine['asi_sha256']==report['asi_sha256'])
 for path,digest in engine['sources'].items():check('flight source unchanged '+path,sha((MOD/path).read_bytes())==digest)
 # Re-run the exact existing engine in its isolated fixture, with project log paths.
 env=os.environ.copy();env.update(LOCALAPPDATA=str(OUT/'runtime-data'),TEMP=str(OUT),TMP=str(OUT));(OUT/'runtime-data').mkdir(exist_ok=True)
 fixture=MOD/'build/heilong2-0.1.0-2976/FlightFixture.exe';scenarios=json.loads((MOD/'build/heilong2-0.1.0-2976/FIXTURE-RESULTS.json').read_text('utf8'))['scenarios'];runs=[]
 for row in scenarios:
  p=subprocess.run([str(fixture),row['scenario']],cwd=OUT,env=env,capture_output=True,timeout=60);(OUT/('flight-'+row['scenario']+'.log')).write_bytes(p.stdout+p.stderr);check('flight fixture '+row['scenario'],p.returncode==0);runs.append({'scenario':row['scenario'],'checks':p.stdout.count(b'PASS '),'sha256':sha(p.stdout+p.stderr)})
 packages=[];overlaps=[]
 for package in (ROOT/'安装包').glob('*.zip'):
  if package.name.startswith('黑龙2-'):continue
  with zipfile.ZipFile(package) as z:
   package_rows=[]
   for name in z.namelist():
    if name.endswith('manifest.json'):
     obj=json.loads(z.read(name));package_rows.extend(x.get('path','') for x in obj.get('files',[]) if isinstance(x,dict))
   packages.append({'name':package.name,'sha256':sha(package.read_bytes())})
   overlaps.extend({'package':package.name,'path':p} for p in package_rows if p.casefold() in {v.casefold() for v in paths})
 check('no current delivery resource overlaps',not overlaps)
 known=json.loads((MOD/'research/COMPATIBILITY-2976.json').read_text('utf8'))
 check('same four code sites, no new entries',report['new_hook_entries']==0 and not known['range_overlaps'])
 compatibility={'game_build':2976,'asi_unchanged':True,'new_hook_entries':0,'prior_site_evidence':str(MOD/'research/COMPATIBILITY-2976.json'),'code_sites':known['new_sites'],'known_other_hook_count':known['known_other_hook_count'],'code_overlaps':known['range_overlaps'],'current_packages':packages,'resource_overlaps':overlaps,'current_game_running':False,'current_module_audit_performed':False,'initialization_log_evidence':'Historical 2976 evidence; the same engine binary is retained. Current game load pending.','old_HeiLong_and_original_flight_mods_must_be_disabled':True,'third_party_full_hooks_verified':False,'game_combination_verified':False}
 (MOD/'research/merge-0.2.0/COMPATIBILITY.json').write_text(json.dumps(compatibility,ensure_ascii=False,indent=2),'utf8')
 result={'passed':True,'checks':len(checks),'checks_detail':checks,'flight_scenarios':runs,'flight_checks':sum(x['checks'] for x in runs),'resources':len(paths),'archive_not_required_for_rebuild':True,'dragon_firebreath_visual_verified':False,'gameplay_verified':False}
 (OUT/'VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:result[k] for k in ['passed','checks','flight_checks','resources','archive_not_required_for_rebuild']},ensure_ascii=False))
if __name__=='__main__':main()
