"""Acceptance gates for the combined both-mount update, with original input guards."""
from pathlib import Path
import sys,json,hashlib,struct,re,zipfile,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/attack-refine-0.3.3-2976'
sys.path.insert(0,str(MOD/'tools'));import build_assets as original;import build_expanded_data as builder;import build_merge
checks=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def check(name,c):
 if not c:raise AssertionError(name)
 checks.append(name)
def reject(name,fn):
 try:fn()
 except (ValueError,IndexError,struct.error):checks.append(name);return
 raise AssertionError('not refused: '+name)
def dds(data):
 check('DDS header',len(data)>=128 and data[:4]==b'DDS ' and struct.unpack_from('<I',data,4)[0]==124 and struct.unpack_from('<I',data,76)[0]==32)
 h,w=struct.unpack_from('<II',data,12);mips=struct.unpack_from('<I',data,28)[0] or 1;fourcc=data[84:88];header=128
 if fourcc==b'DX10':
  fmt,dim,misc,array,alpha=struct.unpack_from('<5I',data,128);check('DX10 supported shape',fmt in (80,98) and dim==3 and array==1);block=8 if fmt==80 else 16;header=148
 else:check('DDS supported format',fourcc in [b'DXT1',b'BC4U',b'BC5U']);block=8 if fourcc in [b'DXT1',b'BC4U'] else 16
 check('DDS dimensions/mips',0<w<=8192 and 0<h<=8192 and 1<=mips<=14)
 need=header+sum(((max(1,w>>i)+3)//4)*((max(1,h>>i)+3)//4)*block for i in range(mips));check('DDS payload including every mip',len(data)==need)
 return {'width':w,'height':h,'mips':mips,'format':fourcc.decode('ascii')}
def main():
 report=json.loads((OUT/'ASSET-BUILD.json').read_text('utf8'));rows=report['resources'];paths={r['path'] for r in rows};check('125 unique assets, one copy each',len(rows)==len(paths)==125)
 for row in rows:check('asset digest '+row['path'],sha((OUT/'assets'/row['path']).read_bytes())==row['sha256'])
 # Native motion records/events/string tables remain intact; only original cap fields change.
 source=next(original.ASSETS.rglob('m0004_ride_dragon_lower.paac')).read_bytes();spec=json.loads((MOD/'src/speed-both-2976.json').read_text('utf8'));new,spans=builder.speed_patch(source,spec);check('61 scoped cap fields',len(spans)==61)
 prior_spec=json.loads((MOD/'src/speed-2976.json').read_text('utf8'));prior,_=original.patch_chart(source,prior_spec)
 for a in prior_spec['actions']:check('previous Dragon speeds retained '+str(a['index']),new[a['start']:a['end']]==prior[a['start']:a['end']])
 audit=json.loads((MOD/'research/native-2976/SPEED-CHART-AUDIT.json').read_text('utf8'));selected={a['index'] for a in spec['actions']}
 for a in audit['actions']:
  if a['index'] not in selected:check('excluded original motion '+str(a['index']),source[a['start']:a['end']]==new[a['start']:a['end']])
 reject('unknown/truncated chart',lambda:builder.speed_patch(source[:-1],spec))
 bad=json.loads(json.dumps(spec));bad['actions'][0]['clip']='other';reject('wrong motion identity',lambda:builder.speed_patch(source,bad))
 # Exact non-target byte comparison for both character rows.
 p='gamedata/binarystaticinfo__/bin/characterinfo.staticinfobody';old=next(original.ASSETS.rglob('characterinfo.staticinfobody')).read_bytes();current=(OUT/'assets'/p).read_bytes();built=json.loads((OUT/'DATA-BUILD.json').read_text('utf8'));changes=next(r['changes'] for r in built['outputs'] if r['path']==p);_,defs=original.table('characterinfo');ranges=[]
 for c in changes:
  pos=next(r[1] for r in defs if r[0]==c['key'])+c['relative_offset'];ranges.append((pos,pos+8));check('character qword '+c['field'],struct.unpack_from('<q',old,pos)[0]==c['from'] and struct.unpack_from('<q',current,pos)[0]==c['to'])
 check('only two character keys edited',set(c['key'] for c in changes)=={1000799,1004233});check('all eight fields and every other character byte protected',len(ranges)==8 and len(old)==len(current) and all(x==y or any(lo<=i<hi for lo,hi in ranges) for i,(x,y) in enumerate(zip(old,current))))
 # The prior visual fix is exactly preserved, without new action events.
 p='actionchart/bin__/upperaction/2_mon/m0004_ride_dragon_upper.paac';import build_attack_refine_assets as breath;old_upper=(MOD/'build/load-fix-0.3.2-2976/assets'/p).read_bytes();patched,breath_report=breath.patch(old_upper);check('native Wyvern breath inputs and complete graph reanchoring',(OUT/'assets'/p).read_bytes()==patched and breath_report['native_dragon_gates_unchanged'])
 skin=[]
 for row in rows:
  if row['path'].endswith('.dds'):skin.append({'path':row['path'],**dds((OUT/'assets'/row['path']).read_bytes())})
 check('91 beige +25 Deepstar DDS verified',len(skin)==116)
 supplied=json.loads((MOD/'src/BEIGE-BLACK-MANIFEST.json').read_text('utf8'))
 for r in supplied['files']:check('chosen variant unchanged '+r['path'],(MOD/'src/beige-black-3663'/r['path']).read_bytes()==(OUT/'assets'/r['path'].split('/',1)[1]).read_bytes())
 prop=next((OUT/'assets/character/modelproperty').rglob('*.pac_xml')).read_bytes();ET.fromstring(b'<Root>'+prop+b'</Root>');refs={x.decode() for x in re.findall(rb'_path="(character/texture/[^"]+\.dds)"',prop)};preflight=json.loads((MOD/'research/expanded-0.3.0/SKIN-PREFLIGHT.json').read_text('utf8'));check('model refs resolve supplied/native',not preflight['unresolved'] and len(refs)==118)
 overlaps=[];packages=[]
 for p in (ROOT/'安装包').glob('*.zip'):
  if p.name.startswith('黑龙2-'):continue
  packages.append({'name':p.name,'sha256':sha(p.read_bytes())})
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('manifest.json'):
     obj=json.loads(z.read(n));overlaps.extend({'package':p.name,'path':r['path']} for r in obj.get('files',[]) if isinstance(r,dict) and r.get('path','').casefold() in {x.casefold() for x in paths})
 check('current packaged resource conflicts absent',not overlaps)
 entry=json.loads((MOD/'research/expanded-0.3.0/native/DAMAGE-ENTRY.json').read_text('utf8'))[0];check('damage code entry independently native and disjoint',entry['entry_rva']=='0x17ae080' and not entry['other_hook_overlaps'])
 fixtures=json.loads((OUT/'FIXTURE-RESULTS.json').read_text('utf8'));check('14 flight+damage startup and refusal scenarios',len(fixtures['scenarios'])==14 and all(x['passed'] for x in fixtures['scenarios']))
 policy=(OUT/'damage-policy-tests.log').read_text('utf8');native_hook=(OUT/'damage-hook-tests.log').read_text('utf8');policy_checks=int(policy.split('CHECKS ')[1].split()[0]);check('native actor-source identity and refusal checks',policy_checks>=227);check('native hook eleven arguments, return and 2000 calls','RESULT failures=0' in native_hook and 'all eleven arguments' in native_hook)
 source_build=json.loads((OUT/'BUILD.json').read_text('utf8'));check('ASI binds compiled source',sha((OUT/'HeiLong2.asi').read_bytes())==source_build['asi_sha256'])
 for p,digest in source_build['sources'].items():check('compiled source hash '+p,sha((MOD/p).read_bytes())==digest)
 result={'passed':True,'checks':len(checks),'details':checks,'assets':125,'dds':skin,'flight_fixture_checks':sum(s['checks'] for s in fixtures['scenarios']),'damage_policy_checks':policy_checks,'native_damage_hook_checks':native_hook.count('PASS '),'new_damage_entry':entry,'code_site_historical_baseline':'research/COMPATIBILITY-2976.json','known_current_module_state':'game not running; no current runtime module hash/initializer confirmation','resource_overlaps':overlaps,'current_packages':packages,'source_ownership_current_game_verification_pending':True,'scope':'both owned mount keys, all negative HP damage x50; no human/horse/NPC/heal','gameplay_verified':False,'source_files_written':False,'real_save_written':False}
 (OUT/'VERIFICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps({k:result[k] for k in ['passed','checks','assets','flight_fixture_checks','damage_policy_checks','native_damage_hook_checks']},ensure_ascii=False))
if __name__=='__main__':main()
