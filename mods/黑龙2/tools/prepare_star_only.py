from pathlib import Path
import shutil,json,hashlib,os,re,sys,struct
M=Path(__file__).resolve().parents[1];S=M/'src/star-only-0.3.4';B=M/'build/star-only-0.3.4-2976';D=M/'research/star-only-0.3.4'
def sha(b):return hashlib.sha256(b).hexdigest()
B.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
if not S.exists():shutil.copytree(M/'src/attack-refine-0.3.3',S)
def edit(p,a,b):
 t=p.read_text('utf8');assert a in t,(p,a);p.write_text(t.replace(a,b),'utf8')
edit(S/'game/damage_policy.h','(character!=1000799&&character!=1004233)','character!=1000799')
edit(S/'game/damage.cpp','DragonWyvernDamage50','DeepstarDamage50')
edit(S/'game/damage.cpp','Dragon/Wyvern source actors','Deepstar source actors')
edit(S/'version.h','0.3.3-attack-refine-test','0.3.4-star-only-test')
edit(S/'core/mod.cpp','    g_enabled.store(','    s.zones=s.abyss=s.town=s.stays=false; // no global mount edits, even with existing INI\n    LOG("[scope] Deepstar only; global patches and shared takeoff disabled");\n    g_enabled.store(')
edit(S/'core/mod.cpp','if(count==2)','if(count==1)')
edit(S/'core/mod.cpp','expected exactly Dragon and Wyvern to be verified','expected only Dragon written; Wyvern native')
edit(S/'core/mod.cpp','original mount scope','Deepstar-only scope')
edit(S/'game/tables.cpp','            if (!WriteF32(def + g_ceilingOff, value))','            if (strcmp(key, "Wyvern") == 0) continue; // preserve native Wyvern height\n            if (!WriteF32(def + g_ceilingOff, value))')
p=S/'HeiLong2.ini';t=p.read_text('utf8').replace('0.1.0','0.3.4')
for key in ['NoFlyZones','AbyssSummon','TownFlight','BlackstarStays']:t=t.replace(key+'=1',key+'=0')
p.write_text('; Deepstar only; shared/global options are forcibly disabled.\n'+t,'utf8')
raw=(Path(os.environ['LOCALAPPDATA'])/'HeiLong2/HeiLong2.log').read_bytes();(D/'observed-0.3.3.log').write_bytes(raw);lines=raw.decode('utf8','replace').splitlines();events=[]
for line in lines:
 m=re.search(r'before=(-?\d+) after=(-?\d+) reason=(\d+) character=(\d+)',line)
 if m:
  before,after,reason,key=map(int,m.groups())
  if key==1000799 and reason==0:assert before<0 and after==before*50;events.append(line)
(D/'DAMAGE-OBSERVED.json').write_text(json.dumps({'log_sha256':sha(raw),'deepstar_scaled_events':len(events),'events':events,'last_summary':next((x for x in reversed(lines) if '[damage] calls=' in x),None),'fireball_breath_individually_identified':False},ensure_ascii=False,indent=2),'utf8')
sys.path.insert(0,str(M/'tools'));import build_assets as old;import build_expanded_data as expanded
rows=[]
def add(path,group,data,origin):
 p=B/'assets'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);rows.append({'path':path,'package_group':group,'size':len(data),'sha256':sha(data),'origin':origin})
path=next(old.ASSETS.rglob('m0004_ride_dragon_lower.paac'));spec=json.loads((M/'src/speed-both-2976.json').read_text('utf8'));spec['actions']=[a for a in spec['actions'] if '/cd_m0004_00_dragon/cd_m0004_00_dragon/' in a['clip']];data,spans=expanded.speed_patch(old.verified_asset(path),spec);add(path.relative_to(old.ASSETS).as_posix(),'0010',data,'native Dragon-only speed')
native,offset,row=old.keyed('characterinfo',1000799);new=bytearray(native)
for rel,before,after in [(169,3600,1),(177,600,2147483647),(2983,200,1000000000)]:assert struct.unpack_from('<q',row,rel)[0]==before;struct.pack_into('<q',new,offset+rel,after)
_,wo,wy=old.keyed('characterinfo',1004233);assert new[wo:wo+len(wy)]==wy
add('gamedata/binarystaticinfo__/bin/characterinfo.staticinfobody','0008',bytes(new),'native key 1000799 only')
skin=json.loads((M/'build/assets-0.1.0-2976/SKIN-VERIFICATION.json').read_text('utf8'))
for r in skin['textures']:add(r['path'],r['group'],(M/'src/reference-skin'/r['path']).read_bytes(),'original Deepstar skin')
(B/'ASSET-BUILD.json').write_text(json.dumps({'resources':rows,'count':len(rows),'speed_spans':spans,'speed_actions':spec['actions'],'character_offset':offset,'wyvern_offset':wo,'wyvern_size':len(wy),'shared_skill_patch_removed':True,'legacy_and_wyvern_resources_removed':True},ensure_ascii=False,indent=2),'utf8')
t=(M/'tests/damage_actor_abi11_fixture.cpp').read_text('utf8').replace('out==-350','out==-7').replace('qualified Wyvern HP multiplied exactly once with return preserved','Wyvern damage unchanged; native return preserved').replace('std::uint64_t(-350)','std::uint64_t(-7)').replace('for(unsigned i=0;i<2000;++i)call','u(def,0,1000799);for(unsigned i=0;i<2000;++i)call');(M/'tests/star_only_abi11_fixture.cpp').write_text(t,'utf8')
t=(M/'tests/damage_actor_policy_tests.cpp').read_text('utf8').replace('for(unsigned key:{1000799u,1004233u})','for(unsigned key:{1000799u})').replace('fixture(false,1004233)','fixture(false,1000799)').replace('{1u,6u,','{1004233u,1u,6u,');(M/'tests/star_only_policy_tests.cpp').write_text(t,'utf8')
print(json.dumps({'resources':len(rows),'scaled_events':len(events),'speed_fields':len(spans)}))
