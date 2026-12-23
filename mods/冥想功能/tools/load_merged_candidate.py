"""Project-only merged release loader; read-only unless --load is explicit."""
import sys,json,argparse,time
from pathlib import Path
sys.dont_write_bytecode=True
import load_native_trial as loader
from probe_running_game import find_game
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--load',action='store_true');a=p.parse_args()
    build=ROOT/'build/release-1.2.0-rc4';m=json.loads((build/'BUILD.json').read_text(encoding='utf-8-sig'))
    if m['version']!='1.2.0-rc4' or len(m['tests'])!=29 or m['portable_load_tests']!='passed':raise ValueError('Unverified release')
    dll=build/'CrimsonMeditation.asi'
    if loader.sha(dll)!=m['asi_sha256'] or m.get('dll_sha256')!=m['asi_sha256']:raise ValueError('Build hash mismatch')
    game=find_game()
    if not game:raise ValueError('Game not running')
    pid=game[0]
    conflicts=[str(x['path']) for x in loader.modules(pid) if x['path'].name.lower()=='crimsonmeditation.asi' or x['path'].name.lower().startswith(('sequence','nativecliptrial','crimsonbackshield'))]
    if conflicts:raise ValueError('Existing mod: '+str(conflicts))
    attempt=build/f'load-attempt-pid-{pid}.json'
    if a.load and attempt.exists():raise ValueError('Already attempted; do not retry')
    loader.ROOT=ROOT;loader.TRIAL=build;loader.DLL=dll;loader.FIXTURE=build/'release_load_host.exe'
    result=loader.run(pid,load=False)
    if a.load:
        attempt.write_text(json.dumps({'preflight':result,'started':time.time(),'outcome':'pending_no_retry'},indent=2))
        result=loader.run(pid,load=True)
        attempt.write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
