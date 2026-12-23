"""Compile and run the production bone lookup in a standalone read-only process."""
from probe_mount import *
import subprocess,os
out=MOD/'build/bone-reader-0.2.4';out.mkdir(parents=True,exist_ok=True);g=find_game();assert g
captures=sorted((MOD/'research/bone-follow-0.2.4/capture').glob('*-horse.jsonl'),key=lambda p:p.stat().st_mtime,reverse=True)
rows=[json.loads(line) for line in captures[0].read_text().splitlines() if line.strip()]
current=next(row for row in reversed(rows) if row.get('pid')==g[0] and row.get('root'))
catalog={'root':current['root']}
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(out/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(out/'zig-local')
exe=out/'bone_reader_host.exe';zig=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
subprocess.run([str(zig),'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-I',str(MOD/'src'),str(MOD/'tests/bone_reader_host.cpp'),'-o',str(exe)],check=True,env=env)
trace=MOD/'research/bone-follow-0.2.4/bone-reader.trace'
args=[str(exe),str(g[0]),hex(g[1]),catalog['root']['entity'],str(trace)]
p=subprocess.run(args,capture_output=True);print(p.stdout.decode());assert p.returncode==0,p.stderr
record=json.loads(p.stdout);record.update(pid=g[0],base=hex(g[1]),root=catalog['root']['entity'],trace=str(trace),native_getter_invoked=False)
(trace.parent/'BONE-READER.json').write_text(json.dumps(record,indent=2))
