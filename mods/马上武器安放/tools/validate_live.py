"""Run the exact C++ snapshot reader in a VM_READ-only host; save trace/replay input."""
from probe_mount import MOD,find_game
import argparse,subprocess,json
from datetime import datetime,timezone
p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--expect',choices=['valid','unavailable'],required=True);a=p.parse_args()
if not a.label.replace('-','').isalnum():raise ValueError('label')
g=find_game()
if not g:raise RuntimeError('game not running')
name=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+a.label
out=MOD/'research';binary=MOD/'build/0.2.3/reader_host.exe'
r=subprocess.run([str(binary),str(g[0]),hex(g[1]),name+'.bin'],cwd=out,capture_output=True)
result=json.loads(r.stdout.decode('utf8'))
result.update(pid=g[0],base=hex(g[1]),returncode=r.returncode,trace=name+'.bin',expected=a.expect)
result['passed']=r.returncode==(0 if a.expect=='valid' else 3)
(out/(name+'.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
if not result['passed']:raise SystemExit(1)
