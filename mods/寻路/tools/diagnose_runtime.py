"""Read-only snapshot of deployed route module and bounded diagnostic globals."""
import sys,json,hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'tools/maintenance'))
import live_conflict_audit as a
pid=a.process_id();mods=a.modules(pid);m=next(x for x in mods if x['name'].lower()=='xunlu.asi')
h=a.K.OpenProcess(0x410,False,pid)
assert h
try:
    rows={hex(r):a.read(h,m['base']+r,n).hex() for r,n in [(0x624390,0xc0),(0x611250,0x50),(0x6112a0,512),(0x6222a0,32),(0x462d20,16),(0x463358,16),(0x46bcc0,128)]}
finally:a.K.CloseHandle(h)
out=ROOT/'research/no-lines-0.1.0';out.mkdir(exist_ok=True)
r=dict(pid=pid,module=m,sha256=hashlib.sha256(Path(m['path']).read_bytes()).hexdigest(),globals=rows,modules=mods)
(out/'live.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
folder=Path(m['path']).parent
for log in folder.glob('XunLu-*.log'):(out/log.name).write_bytes(log.read_bytes())
print(json.dumps({k:v for k,v in r.items() if k!='modules'},ensure_ascii=False,indent=2))
