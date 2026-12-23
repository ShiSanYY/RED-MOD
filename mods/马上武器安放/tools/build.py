"""Build/test only within this Mod. No game deployment or process modification."""
from pathlib import Path
import os, sys, shutil, subprocess, json, hashlib
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
SRC=MOD/'src';OUT=MOD/'build/0.2.9';OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'SEALED.json').exists():raise RuntimeError('sealed build')
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from prepare_dependency import prepare
DEP=OUT/'dependency'
if not (DEP/'PATCH.json').exists():prepare(ROOT/'mods/无限生存与风雨项链零冷却/vendor/safetyhook-0.6.9',DEP)
for name in ('observer_host.hpp','prepare_hook.hpp','startup_retry.hpp'):
    shutil.copyfile(ROOT/'mods/提灯按需显示/src/vendor'/name,DEP/name)
ZIG=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(OUT/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(OUT/'zig-local')
def run(args,name,timeout=240):
    p=subprocess.run(list(map(str,args)),cwd=MOD,env=env,capture_output=True,timeout=timeout)
    (OUT/(name+'.log')).write_bytes(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(name+'\n'+(p.stdout+p.stderr).decode('utf8','replace')[-3500:])
    print(name+': PASS',flush=True)
    return p.stdout.decode('utf8','replace')
flags=[ZIG,'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-DZYDIS_STATIC_BUILD','-I',DEP,'-I',SRC]
if not (DEP/'hook.obj').exists():run([x for x in flags if x!='-Werror']+['-c',DEP/'safetyhook.cpp','-o',DEP/'hook.obj'],'dependency')
if not (DEP/'zydis.obj').exists():run([ZIG,'cc','-O2','-DZYDIS_STATIC_BUILD','-I',DEP,'-c',DEP/'Zydis.c','-o',DEP/'zydis.obj'],'zydis')
objects=[DEP/'hook.obj',DEP/'zydis.obj']
checks={}
run(flags+[MOD/'tests/policy_tests.cpp','-o',OUT/'policy_tests.exe'],'compile-policy')
checks['policy']=run([OUT/'policy_tests.exe'],'policy',60)
run(flags+[MOD/'tests/memory_tests.cpp','-o',OUT/'memory_tests.exe'],'compile-memory')
checks['memory']=run([OUT/'memory_tests.exe'],'memory',60)
run(flags+[MOD/'tests/fade_tests.cpp','-o',OUT/'fade_tests.exe'],'compile-fade')
checks['fade']=run([OUT/'fade_tests.exe'],'fade',60)
run(flags+[MOD/'tests/ease_tests.cpp','-o',OUT/'ease_tests.exe'],'compile-ease')
checks['ease']=run([OUT/'ease_tests.exe'],'ease',60)
run(flags+[MOD/'tests/waist_tests.cpp','-o',OUT/'waist_tests.exe'],'compile-waist')
checks['waist']=run([OUT/'waist_tests.exe'],'waist',60)
run(flags+[MOD/'tests/horse_world_tests.cpp','-o',OUT/'horse_world_tests.exe'],'compile-horse-world')
checks['horse_world']=run([OUT/'horse_world_tests.exe'],'horse-world',60)
run(flags+[MOD/'tests/bone_tests.cpp','-o',OUT/'bone_tests.exe'],'compile-bone')
checks['bone']=run([OUT/'bone_tests.exe'],'bone',60)
run(flags+[MOD/'tests/frame_tests.cpp',MOD/'tests/frame_fixture.S',*objects,'-o',OUT/'frame_tests.exe'],'compile-frame')
checks['frame']=run([OUT/'frame_tests.exe'],'frame',60)
run(flags+[MOD/'tests/event_tests.cpp',MOD/'tests/event_fixture.S',*objects,'-o',OUT/'event_tests.exe'],'compile-event')
checks['event']=run([OUT/'event_tests.exe'],'event',60)
run(flags+[MOD/'tests/reader_host.cpp','-o',OUT/'reader_host.exe'],'compile-reader')
run(flags+['-shared',SRC/'runtime.cpp',*objects,'-lbcrypt','-luser32','-o',OUT/'MaShangWuQiAnFang.asi'],'compile-asi')
host=ROOT/'tools/patch-coordination/build/load_host.exe'
for name in ('load_host.exe','CrimsonDesert.exe'):
    shutil.copyfile(host,OUT/name)
    checks[name]=run([OUT/name,OUT/'MaShangWuQiAnFang.asi','MaShangWuQiAnFangStatus',2],'reject-'+name,30)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record={'version':'0.2.9','asi_sha256':sha(OUT/'MaShangWuQiAnFang.asi'),
 'checks':checks,'sources':{str(p.relative_to(MOD)):sha(p) for folder in (SRC,MOD/'tests') for p in folder.rglob('*') if p.is_file()},
 'gameplay_verified':False,'deployed':False}
(OUT/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
(MOD/'research/runtime').mkdir(exist_ok=True)
print('BUILD AND LOCAL CHECKS COMPLETE',flush=True)
