from pathlib import Path
import sys,hashlib,json,re,subprocess
import pefile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[1]; B=R/'build/candidate-0.1.0'
sys.path.insert(0,str(R.parent/'冥想功能/tools'))
from probe_running_game import find_game,Reader
exe=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
assert hashlib.sha256(exe.read_bytes()).hexdigest()==expected
p=pefile.PE(str(exe),fast_load=True)
sites=[(int(a,16),bytes.fromhex(b)) for a,b in re.findall(r'code\(0x([0-9a-f]+),"([0-9a-f]+)"\)',(R/'src/runtime.cpp').read_text())]
assert len(sites)==3 and all(p.get_data(a,len(b))==b for a,b in sites)
for name in ['policy','frame','load']:assert (B/(name+'-results.txt')).read_text('utf-8-sig').startswith('PASS ')
asi=B/'CrimsonBackBowHide.asi'; binary=asi.read_bytes(); mod=pefile.PE(data=binary)
assert mod.FILE_HEADER.Machine==0x8664 and mod.FILE_HEADER.Characteristics&0x2000
assert bytes.fromhex(expected) in binary
report={'game_sha256':expected,'asi_sha256':hashlib.sha256(binary).hexdigest(),'static_sites':[{ 'rva':hex(a),'bytes':b.hex()} for a,b in sites],
 'tests':['10000 material leases','60000 frame fixtures with all six install orders','wrong host rejection'], 'gameplay_verified':False,'game_files_written':False}
if '--live' in sys.argv:
 game=find_game();assert game and Path(game[3]).resolve()==exe.resolve()
 r=Reader(*game[:3])
 try:assert all(r.read(game[1]+a,len(b))==b for a,b in sites)
 finally:r.close()
 run=subprocess.run([str(B/'reader_host.exe'),str(game[0]),hex(game[1])],capture_output=True,text=True)
 report['reader']=json.loads(run.stdout);report['pid']=game[0]
 (B/'reader-attempt.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 assert run.returncode==0 and report['reader']['valid']
 assert any(x['target_back'] for x in report['reader']['models'])
 report['live_entry_checks']=True
 (B/'verification-live.json').write_text(json.dumps(report,indent=2),encoding='utf8')
else:(B/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))
