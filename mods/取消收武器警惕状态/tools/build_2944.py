"""Build current leaf callback and run bridge/scope regressions, no deployment."""
from pathlib import Path
import sys,json,re,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=MOD/'tests/game-2944'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(parents=True,exist_ok=True)
 dep=MOD/'build/patch-coordination-1.0.2/dependency';objects=[dep/'hook.obj',MOD/'build/patch-coordination-1.0.2/zydis.obj',src/'native_bridge.S']
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 for name in ['bridge_tests','release_policy_tests']:
  text=(MOD/'tests/game-2850'/(name+'.cpp')).read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  if name=='release_policy_tests':text=text.replace('f.r12=holder.addr()','f.r13=holder.addr()').replace('return_address)+0x80','return_address)+0xa0')
  if name=='release_policy_tests':
   text=text.replace('int main(){',(MOD/'tests/cache-fixture-prefix.inl').read_text('utf8')+'\nint main(){')
   text=text.replace('    std::puts(', (MOD/'tests/cache-fixture-body.inl').read_text('utf8')+'\n    std::puts(')
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  extra=[MOD/'tests/game-2850/bridge_fixture.S'] if name=='bridge_tests' else []
  run(flags(dep,src)+[tests/(name+'.cpp'),*extra,*objects,'-lbcrypt','-o',out/(name+'.exe')],out,'compile-'+name)
  print(run([out/(name+'.exe')],out,'run-'+name))
 asi=out/'QuXiaoJingJieZhuangTai.asi'
 run(flags(dep,src)+['-shared',src/'sheathed_alert.cpp',*objects,'-lbcrypt','-o',asi],out,'compile-asi')
 for host in ['load_host.exe','CrimsonDesert.exe']:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'SheathedAlertStatus',2],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'1.0.4','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
