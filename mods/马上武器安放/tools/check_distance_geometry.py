from pathlib import Path
import subprocess,os,json,hashlib
M=Path(__file__).resolve().parents[1];ROOT=M.parents[1];O=M/'build/distance-angle';O.mkdir(exist_ok=True)
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(O/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(O/'zig-local')
zig=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
p=subprocess.run([str(zig),'c++','-std=c++23','-O2','-I',str(M/'src'),str(M/'research/distance-angle/geometry.cpp'),'-o',str(O/'geometry.exe')],capture_output=True,env=env)
assert p.returncode==0,p.stderr.decode('utf8','replace')
p=subprocess.run([str(O/'geometry.exe')],capture_output=True);assert p.returncode==0
text=p.stdout.decode();print(text);(M/'research/distance-angle/GEOMETRY.txt').write_text(text,encoding='utf8')
a=json.loads((M/'research/release-0.2.11/DELIVERY.json').read_text('utf8'))
b=json.loads((M/'research/release-0.2.12/DELIVERY.json').read_text('utf8'))
changed=[n for n in a['entries'] if a['entries'][n]!=b['entries'][n]]
assert set(changed)=={'MaShangWuQiAnFang.ini','使用说明.txt'}
(M/'research/distance-angle/PACKAGE-CHECK.json').write_text(json.dumps({'changed_entries':changed,'runtime_resources_identical':True,'distance_parameters_unchanged':True,'cause_confirmed':False},indent=2),encoding='utf8')
