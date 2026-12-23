"""Build isolated current source and migrate existing meaningful regressions."""
from pathlib import Path
import sys,json,re,hashlib,shutil
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

def main():
 src=MOD/'src/game-2944';out=MOD/'build/game-2944';tests=MOD/'tests/game-2944'
 out.mkdir(parents=True,exist_ok=True);tests.mkdir(parents=True,exist_ok=True)
 mapping=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
 mapping.pop('0xf68b9',None)
 dep=MOD/'build/dependency'
 names=['policy_tests','auto_tests','learning_tests','element_tests','completion_tests']
 for name in names:
  text=(MOD/'tests'/(name+'.cpp')).read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})\b',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  for old,new in [('2061','2069'),('10785','10798'),('30894','30951'),('9198*8','9199*8'),('9197+i','9198+i'),('4882+i','4883+i')]:text=text.replace(old,new)
  text=text.replace('bad.list+18,std::uint16_t(9202)','bad.list+18,std::uint16_t(65534)')
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  run(flags(dep,src)+['-UNDEBUG',tests/(name+'.cpp'),'-o',out/(name+'.exe')],out,'compile-'+name)
  print(run([out/(name+'.exe')],out,'run-'+name))
 asi=out/'JiNeng.asi'
 run(flags(dep,src)+['-shared',src/'runtime.cpp',dep/'hook.obj',dep/'zydis.obj','-lbcrypt','-luser32','-o',asi],out,'compile-asi')
 for host in ['load_host.exe','CrimsonDesert.exe']:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'JiNengStatus',3],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'0.3.8','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'regressions':names,'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
