"""Build current native hooks and identity tests; resource table rebase separate."""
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
 names=['registry_reader_test','scope_test','record_slots_test','hand_scope_test','hand_hook_install_test']
 for name in names:
  text=(MOD/'src/hand-event-0.6.5'/(name+'.cpp')).read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),text)
  (tests/(name+'.cpp')).write_text(text,encoding='utf8')
  run(flags(dep,src)+['-UNDEBUG',tests/(name+'.cpp'),*objects,'-o',out/(name+'.exe')],out,'compile-'+name)
  print(run([out/(name+'.exe')],out,'run-'+name))
 asi=out/'BiJiAoNeiTiHuan.asi'
 run(flags(dep,src)+['-shared',src/'runtime.cpp',*objects,'-lbcrypt','-o',asi],out,'compile-asi')
 for host in ['load_host.exe','CrimsonDesert.exe']:
  shutil.copyfile(COMMON/'load_host.exe',out/host)
  print(run([out/host,asi,'BiJiAoNeiTiHuanStatus',3],out,'reject-'+host))
 (out/'BUILD.json').write_text(json.dumps({'version':'0.6.6','game_build':'1.0.0.2944','asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest(),'gameplay_verified':False,'deployed':False},indent=2),encoding='utf8')

if __name__=='__main__':main()
