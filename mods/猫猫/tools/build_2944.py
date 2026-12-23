"""Current-build isolated build, fixtures, and read-only probe."""
from pathlib import Path
import sys,json,re,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=MOD/'tests/game-2944'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(parents=True,exist_ok=True)
 dep=COMMON/'standard';objects=[dep/'hook.obj',COMMON/'zydis.obj']
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 mapping['0x6c2e2e8']={'new':'0x6d69ac8'}
 asi=out/'MaoMao.asi'
 run(flags(dep,src)+['-shared',src/'runtime.cpp',*objects,'-lbcrypt','-o',asi],out,'compile-asi')
 for name in ['request_tests','native_equipment_tests','inventory_api_tests','hook_tests','probe']:
  text=(MOD/'src/equipment-toggle'/(name+'.cpp')).read_text('utf8')
  text=text.replace('../skill-diagnostic/observer_host.hpp','observer_host.hpp')
  text=text.replace('PROCESSENTRY32W process{sizeof(process)};','PROCESSENTRY32W process{}; process.dwSize=sizeof(process);').replace('MODULEENTRY32W module{sizeof(module)};','MODULEENTRY32W module{}; module.dwSize=sizeof(module);')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  extra=['-municode',*objects] if name=='hook_tests' else []
  run(flags(dep,src)+['-UNDEBUG',tests/(name+'.cpp'),*extra,'-lbcrypt','-o',out/(name+'.exe')],out,'compile-'+name)
  if name!='probe':print(run([out/(name+'.exe')]+([asi] if name=='hook_tests' else []),out,'run-'+name))
 shutil.copyfile(COMMON/'load_host.exe',out/'CrimsonDesert.exe')
 print(run([out/'CrimsonDesert.exe',asi,'MaoMaoStatus',3],out,'reject-hash'))
 (out/'BUILD.json').write_text(json.dumps({'version':'0.2.1','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'gameplay_verified':False,'deployed':False,'status':'native API review and live probe pending'},indent=2),encoding='utf8')

if __name__=='__main__':main()
