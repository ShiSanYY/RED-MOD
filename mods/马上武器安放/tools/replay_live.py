from pathlib import Path
import json,subprocess,os,hashlib
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1];OUT=MOD/'build/0.2.9'
metadata=sorted(MOD.glob('research/*-mounted.json'),key=lambda p:p.stat().st_mtime)[-1]
record=json.loads(metadata.read_text());assert record['passed'] and record['valid']
zig=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local')
exe=OUT/'replay_tests.exe'
r=subprocess.run([str(zig),'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-I',str(MOD/'src'),str(MOD/'tests/replay_tests.cpp'),'-o',str(exe)],capture_output=True,env=env)
(OUT/'compile-replay.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
logs=[]
obstacle=sorted(MOD.glob('research/*-obstacle-parented.json'))[-1]
for input_path in (metadata,obstacle):
    item=json.loads(input_path.read_text());assert item['passed'] and item['valid']
    r=subprocess.run([str(exe),item['base'],item['trace']],cwd=MOD/'research',capture_output=True)
    assert r.returncode==0,(r.stdout+r.stderr)
    logs.append(r.stdout);print(r.stdout.decode())
(OUT/'replay.log').write_bytes(b''.join(logs))
build=json.loads((OUT/'BUILD.json').read_text('utf8'));build['checks']['live_replay']=b''.join(logs).decode()
build['obstacle_reader_live_record']=str(obstacle.relative_to(MOD))
for key in list(build['sources']):
    if Path(key).as_posix()=='tests/replay_tests.cpp':del build['sources'][key]
build['sources'][str(Path('tests')/'replay_tests.cpp')]=hashlib.sha256((MOD/'tests/replay_tests.cpp').read_bytes()).hexdigest()
build['reader_live_record']=str(metadata.relative_to(MOD));build['reader_live_passed']=True
(OUT/'BUILD.json').write_text(json.dumps(build,ensure_ascii=False,indent=2),encoding='utf8')
