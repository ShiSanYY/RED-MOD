import hashlib,json,shutil,subprocess
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/update-2850';asi=OUT/'CrimsonSurvival.asi'
p=pefile.PE(str(asi));assert p.FILE_HEADER.Machine==0x8664 and p.FILE_HEADER.Characteristics&0x2000
exports={s.name.decode() for s in p.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
assert {'CrimsonSurvivalInitializationResult','CrimsonSurvivalStop','SurvivalStartResources','SurvivalStartProtection'}<=exports
cases=[]
for name,expected,disabled,renamed in [('plain',3,False,False),('含空格 的目录',3,True,False),('wrong_game_hash',10,False,True)]:
 folder=OUT/'load-tests'/name;folder.mkdir(parents=True,exist_ok=True)
 target=folder/asi.name;shutil.copy2(asi,target)
 host=folder/('CrimsonDesert.exe' if renamed else 'dmm_load_host.exe');shutil.copy2(OUT/'dmm_load_host.exe',host)
 keys=['InfiniteHealth','InfiniteStamina','InfiniteSpirit','ZeroNecklaceCooldown','DrowningProtection','InstantDeathProtection']
 (folder/'CrimsonSurvival.ini').write_text('[Features]\n'+'\n'.join(k+'='+('0' if disabled else '1') for k in keys)+'\n',encoding='ascii')
 result=subprocess.run([str(host),str(target),str(expected),'0' if disabled else '63'],capture_output=True,text=True,timeout=20)
 if result.returncode:raise RuntimeError((name,result.returncode,result.stdout,result.stderr))
 cases.append({'name':name,'expected':expected,'stdout':result.stdout.strip()})
report={'version':'1.0.4','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'automatic_load_tests':cases,'dmm_deployment_tested':False,'game_death_tests':'waived_by_user','source_retained':True,'game_version':'1.0.0.2850','game_sha256':'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e','gameplay_verified':False}
(OUT/'BUILD.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
