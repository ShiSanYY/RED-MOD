from pathlib import Path
import sys,json,hashlib,re,subprocess,argparse
import pefile
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent/'冥想功能/tools'))
from probe_running_game import Reader,find_game
EXPECTED='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--build',default='release-1.0.0');args=p.parse_args()
out=(ROOT/'build'/args.build).resolve()
if not out.is_relative_to(ROOT/'build'):raise SystemExit('Invalid build path')
source=(ROOT/'src/runtime.cpp').read_text('utf8')
sites=[(int(a,16),bytes.fromhex(b)) for a,b in re.findall(r'code\(0x([0-9a-f]+),"([0-9a-f]+)"\)',source)]
game=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
data=game.read_bytes()
if hashlib.sha256(data).hexdigest()!=EXPECTED:raise SystemExit('Game changed')
pe=pefile.PE(data=data,fast_load=True)
report={'game_sha256':EXPECTED,'static_sites':[], 'live':None}
baseline=ROOT/'build/candidate-0.1.0/src-snapshot'
for name in ['lantern_policy.hpp']:
    if (ROOT/'src'/name).read_bytes()!=(baseline/name).read_bytes():raise SystemExit('Accepted visual source changed: '+name)
old=(baseline/'runtime.cpp').read_text('utf8')
current=(ROOT/'src/runtime.cpp').read_text('utf8')
old_frame=old[old.index('void before('):old.index('DWORD WINAPI worker')].replace('    update_actions(s.actor);\n','')
new_frame=current[current.index('void before('):current.index('DWORD WINAPI worker')]
if old_frame!=new_frame:raise SystemExit('Accepted frame implementation changed')
report['visibility_schedule_and_alpha_policy_unchanged']=True
report['visibility_reader_change']='Third distinct mesh CD_Wagon_Lantern_Ring on shared lantern entity; no light/FX API changes.'
visual_base=ROOT/'build/candidate-0.1.2/src-snapshot'
for name in ['lantern_memory.hpp','lantern_policy.hpp']:
    if (ROOT/'src'/name).read_bytes()!=(visual_base/name).read_bytes():raise SystemExit('User accepted visual implementation changed: '+name)
accepted=(visual_base/'runtime.cpp').read_text('utf8')
remove=['#include "gesture_resolver.hpp"\n','#include "gesture_request.hpp"\n','#include "body_follow.hpp"\n','#include "gesture_runtime.inl"\n','    init_gesture();\n']
for line in remove:accepted=accepted.replace(line,'')
accepted='\n'.join(x for x in accepted.split('\n') if not any(n in x for n in ['LanternEmptyHandStatus','LanternGestureReplaced','LanternGestureUnresolved','LanternGestureRejected','LanternBodyFollowed']))
if current!=accepted:raise SystemExit('Unexpected runtime change outside action removal')
if set(a for a,b in sites)!={0xa55e9a,0xa55edc,0x2cbb2d0}:raise SystemExit('Unexpected native runtime entry')
report['animation_hook_removed']=True
report['accepted_0_1_2_visual_implementation_unchanged']=True
for rva,expected in sites:
    actual=pe.get_data(rva,len(expected));report['static_sites'].append({'rva':hex(rva),'match':actual==expected,'actual':actual.hex()})
if not all(r['match'] for r in report['static_sites']):
    print(json.dumps(report,indent=2));raise SystemExit('Native code contract differs')
binary=(out/'CrimsonLanternVisibility.asi').read_bytes();module=pefile.PE(data=binary)
report['asi_sha256']=hashlib.sha256(binary).hexdigest()
exports=[e.name.decode() for e in module.DIRECTORY_ENTRY_EXPORT.symbols if e.name]
if any(x in n for n in exports for x in ['Gesture','EmptyHand','BodyFollow']):raise SystemExit('Action export remains')
report['exports']=exports
report['imports']=[e.dll.decode() for e in module.DIRECTORY_ENTRY_IMPORT]
allowed={'kernel32.dll','ntdll.dll','bcrypt.dll','msvcrt.dll','user32.dll','advapi32.dll'}
allowed.update('api-ms-win-crt-'+part+'-l1-1-0.dll' for part in ['private','runtime','string','stdio','heap','convert','locale'])
if not all(i.lower() in allowed for i in report['imports']):raise SystemExit('Unexpected runtime dependency: '+repr(report['imports']))
if module.FILE_HEADER.Machine!=0x8664 or not module.FILE_HEADER.Characteristics&0x2000:raise SystemExit('Not x64 DLL')
if bytes.fromhex(EXPECTED) not in binary:raise SystemExit('Missing game hash guard')
for test in ['policy','frame','load']:
    text=(out/(test+'-results.txt')).read_text('utf-8-sig')
    if not text.startswith('PASS '):raise SystemExit('Missing test '+test)
if args.live:
    found=find_game()
    if not found:raise SystemExit('Game not running')
    pid,base,size,path=found
    if Path(path).resolve()!=game.resolve():raise SystemExit('Wrong game path')
    reader=Reader(pid,base,size)
    try:
        live=[]
        # 0.1.0 remains running: its accepted pre/post visual hooks are expected
        # to occupy these two sites. Their on-disk contracts still pass above.
        # New gesture entry and every native API must match live bytes exactly.
        for rva,expected in sites:
            if rva in (0xa55e9a,0xa55edc,0x2daded0):continue
            actual=reader.read(base+rva,len(expected));live.append({'rva':hex(rva),'match':actual==expected,'actual':actual.hex()})
    finally:reader.close()
    run=subprocess.run([str(out/'reader_host.exe'),str(pid),hex(base)],capture_output=True,text=True)
    report['live']={'pid':pid,'sites':live,'production_reader':json.loads(run.stdout),'reader_exit':run.returncode,'access':'PROCESS_VM_READ only',
      'occupied_hook_sites':'Existing test mod owns pre/post sites; static contracts and frame fixtures cover original bytes. Alpha setter verified live. New release has no animation hook.'}
    if not all(r['match'] for r in live) or run.returncode:
        (out/'live-contract-rejected.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        raise SystemExit(json.dumps(report,indent=2))
report.update(gameplay_verified=False,light_visual_verified=False,empty_hand_visual_verified=False,game_files_written=False)
(out/('verification-live.json' if args.live else 'verification.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
