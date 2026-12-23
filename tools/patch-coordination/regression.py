from build_updates import *
CASES={
 'GongMoXingXiuFu':[('frame',['tests/frame_tests.cpp','tests/frame_fixture.S'])],
 'TiDengYinCang':[('frame',['tests/frame_tests.cpp','tests/frame_fixture.S'])],
 'HuoQiangMianZhuangDan':[('release',['tests/game-2850/release_tests.cpp','tests/game-2850/bridge_fixture.S','@native_bridge.S'])],
 'QuXiaoJingJieZhuangTai':[('bridge',['tests/game-2850/bridge_tests.cpp','tests/game-2850/bridge_fixture.S','@native_bridge.S']),('policy',['tests/game-2850/release_policy_tests.cpp','@native_bridge.S'])],
 'MingXiang':[('environment',['tests/speed_environment_adapter_tests.cpp','tests/game-2850/environment_clock_fixture.S']),('leaf',['tests/leaf_filter_tests.cpp'])],
 'ShengJiDongHua':[('mid',['tests/mid_hook_tests.cpp','tests/mid_fixture.S']),('actions',['tests/action_tests.cpp'])],
 'ShengCunHeLengQue':[('near',['tests/game-2850/near_allocator_tests.cpp']),('first',['tests/game-2850/dmm_first_hook.cpp']),('retry',['tests/game-2850/startup_retry_tests.cpp'])]}
results=[]
for folder,name,version,source,entries,symbol,wrong_name,wrong_hash in SPECS:
 mod=ROOT/'mods'/folder;out=mod/'build'/('patch-coordination-'+version);src=mod/'src'/('patch-coordination-'+version);dep=out/'dependency'
 for label,files in CASES[name]:
  sources=[src/p[1:] if p.startswith('@') else mod/p for p in files]
  extra=['-mavx']
  if name=='MingXiang':extra+=['-DSEQUENCE_WEATHER_NATIVE','-DSEQUENCE_EQUIPMENT_V9','-DMEDITATION_NPC_FACTOR=15','-I',out]
  if name=='ShengCunHeLengQue':extra+=['-DSURVIVAL_DMM']
  exe=out/('regression-'+label+'.exe')
  run(flags(dep,src)+extra+sources+[dep/'hook.obj',out/'zydis.obj','-lbcrypt','-luser32','-o',exe],out,'regression-'+label+'-compile')
  output=run([exe],out,'regression-'+label,60)
  results.append({'mod':folder,'test':label,'passed':True,'output':output})
 # Validate each actual binary carries the same protocol and required imports.
 import pefile
 binary=out/(name+'.asi');raw=binary.read_bytes()
 assert 'Local\\REDMOD.PatchCoordinator.v1.%lu'.encode('utf-16le') in raw
 pe=pefile.PE(str(binary));imports={i.name for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports}
 assert {b'CreateMutexW',b'WaitForSingleObject',b'ReleaseMutex'}<=imports
 record=json.loads((out/'BUILD.json').read_text('utf8'))
 record['regressions']=[r for r in results if r['mod']==folder];record['mutex_protocol_binary_verified']=True
 (out/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
(COMMON/'REGRESSIONS.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
print(f'{len(results)} regressions passed; all seven binaries have v1 mutex imports/name',flush=True)
