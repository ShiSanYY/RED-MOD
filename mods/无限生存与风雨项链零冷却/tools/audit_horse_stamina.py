"""Bind source, native evidence, live baseline and isolated regressions."""
from prepare_horse_stamina import *
import re,subprocess

def main():
 src=MOD/'src/horse-stamina-1.0.8';build=MOD/'build/horse-stamina-1.0.8'
 record=json.loads((build/'BUILD.json').read_text('utf8'))
 assert record['version']=='1.0.8' and record['asi_sha256']==sha((build/'ShengCunHeLengQue.asi').read_bytes())
 assert record['source_hashes']=={p.name:sha(p.read_bytes()) for p in src.iterdir() if p.is_file()}
 old=MOD/'build/horse-stamina-baseline-1.0.7/src/game-2944'
 changes=[p.name for p in old.iterdir() if p.read_bytes()!=(src/p.name).read_bytes()]
 assert sorted(changes)==['resource_runtime.cpp','runtime_config.hpp']
 before=(old/'resource_runtime.cpp').read_text('utf8');after=(src/'resource_runtime.cpp').read_text('utf8')
 # Exact guard checks and hook creation/enable code remain the delivered version.
 def init(s):return s[s.index('extern "C" __declspec(dllexport) DWORD WINAPI StartMod'):s.index('extern "C" __declspec(dllexport) DWORD WINAPI StopMod')]
 assert init(before)==init(after)
 # Original player algorithm is unchanged apart from its function name.
 original=before[before.index('bool full_value('):before.index('void on_commit(')]
 current=after[after.index('bool player_full_value('):after.index('bool full_value(')]
 assert original.replace('bool full_value(','bool player_full_value(',1)==current
 data=GAME.read_bytes();assert sha(data)==EXPECTED;pe=pefile.PE(data=data,fast_load=True)
 hooks=json.loads((ROOT/'research/update-2944/HOOK-RANGES.json').read_text('utf8'))
 assert not hooks['overlaps'] and len(hooks['hooks'])==50
 spans={0xcaf70fb:6,0x17add40:5,0x17b4213:5,0x17add45:5,0x17992a5:8,0x2409240:5,0x2409310:5,0x17b40c0:5}
 own=[]
 for h in hooks['hooks']:
  if h['mod']!=MOD.name:continue
  r=int(h['rva'],16);assert r in spans
  assert pe.get_data(r,16).hex()==h['native_bytes']
  own.append({**h,'covered_bytes':spans[r],'end_exclusive':hex(r+spans[r])})
 assert len(own)==8
 for a in own:
  for b in hooks['hooks']:
   if b['mod']==MOD.name:continue
   ar=int(a['rva'],16);br=int(b['rva'],16);bs=b.get('covered_bytes',b['audit_bytes'])
   assert not(ar<br+bs and br<ar+a['covered_bytes'])
 live=json.loads((OUT/'SERVER-AND-MODULES-4860.json').read_text('utf8'))
 expected={'BiJiAoNeiTiHuan.asi':('BiJiAoNeiTiHuanStatus',2),'GongMoXingXiuFu.asi':('BackBowVisibilityStatus',3),
  'HuoQiangMianZhuangDan.asi':('FirearmReloadStatus',3),'JiNeng.asi':('JiNengStatus',2),'MaoMao.asi':('MaoMaoStatus',1),
  'MaShangWuQiAnFang.asi':('MaShangWuQiAnFangStatus',3),'MingXiang.asi':('CrimsonMeditationInitializationResult',0),
  'QuXiaoJingJieZhuangTai.asi':('SheathedAlertStatus',3),'ShengCunHeLengQue.asi':('CrimsonSurvivalInitializationResult',2),
  'TiDengYinCang.asi':('LanternVisibilityStatus',3)}
 for name,(key,value) in expected.items():
  module=next(x for x in live['modules'] if x['name']==name)
  assert module['matches_delivery'] and module['states'][key]==value
 assert 'accepted=2 rejected=38' in (OUT/'production-reader-result.txt').read_text('utf8')
 for test in record['regressions']:assert (build/('run-'+test+'.log')).stat().st_size>0
 upstream=MOD/'research/third_party/stamina-master'
 commit=subprocess.check_output(['git','-C',str(upstream),'rev-parse','HEAD'],text=True).strip()
 source_record={'url':'https://github.com/shin2344234/stamina-master','commit':commit,
  'license':(upstream/'LICENSE').read_text('utf8'),'reference_files':{str(p.relative_to(upstream)):sha(p.read_bytes()) for p in [upstream/'mod/src/game/stamina.cpp',upstream/'mod/src/game/signatures.h',upstream/'LICENSE']},
  'use':'Research reference only: shared gait regen scaling informed review; no upstream hooks/table writes/binary imported. Current-ridden-horse full-value policy uses existing project resource hooks.'}
 save(OUT/'UPSTREAM.json',source_record)
 save(OUT/'VALIDATION-1.0.8.json',{'version':'1.0.8','asi_sha256':record['asi_sha256'],'changed_existing_sources':changes,
  'new_source':'horse_resource.hpp','existing_player_logic_and_initialization_unchanged':True,'hooks':own,
  'project_hook_count':50,'new_hooks':0,'overlaps':[],'live_before_change':live['pid'],
  'ten_old_modules_ready':True,'third_party_limit':'CrimsonRoute internals and possible load orders not fully verified; StaminaMaster is not installed and should not be co-enabled.',
  'production_reader':'Actual C++ resolver on live horse, two stamina records accepted and 38 other resources excluded; no process writes.',
  'offline_regressions':record['regressions'],'regression_logs':{n+'.log':sha((build/(n+'.log')).read_bytes()) for n in ['run-'+v for v in record['regressions']]},
  'evidence_sha256':{n:sha((OUT/n).read_bytes()) for n in ['SERVER-AND-MODULES-4860.json','production-reader-memory.txt','production-reader-identity.txt','NATIVE-EVIDENCE.json']},
  'new_binary_loaded_in_game':False,'gameplay_verified':False,'game_source_written':False})
 save(OUT/'REGRESSION-FINDINGS.json',{'fixed':'Mid-read dismount after the earlier parent-ID read could pass the final identity gate; mounted_still now reads parent ID last.',
  'test_fixture_correction':'The initially chosen adjacent ID already belonged to another real registry actor; use a distinct generation ID for synthetic replacement, keeping exact-ID rejection.',
  'runtime_budget':'Horse cold registry scan has a separate 128 KiB bounded reader, at most once per 100 ms per callback thread; existing player 4 KiB reader unchanged. Captured warm server fallback consumed 2380 bytes.'})
 print('PASS source/native/hook/ten-module baseline gates; new binary gameplay remains pending.')
if __name__=='__main__':main()
