"""Build a one-shot native entity transaction test. All outputs stay in project/build."""
import hashlib,json,os,shutil,subprocess,zipfile
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/campfire-repeatable-0.6.0'
OUT.mkdir(parents=True,exist_ok=True)
if (OUT/'DELIVERED.json').exists():raise ValueError('Do not overwrite delivered test')
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Wrong game build')
pe=pefile.PE(data=data,fast_load=True)
rvas=[0x26e2930,0x26e2770,0xfbe3560,0x26cc990,0x26cd180,0xfbcb320,
      0x25f3880,0x26cd3b0,0x26e3bb0,0xfbf0d70,0xfbc8b60,0x2a2c7e0,0x2800230,0x1fb4500,0xdd0ba80,0x46ff71c,0x46ff61c,0x282a470,0xfe6bb00]
guards=[{'rva':hex(r),'bytes':pe.get_data(r,16).hex()} for r in rvas]
header='#pragma once\n#include <array>\n#include <cstdint>\nstruct EntityGuard {std::uintptr_t rva;std::array<unsigned char,16> bytes;};\ninline constexpr EntityGuard entity_guards[]={\n'
for g in guards:header+='{'+g['rva']+', {'+','.join('0x'+g['bytes'][i:i+2] for i in range(0,32,2))+'}},\n'
(OUT/'entity_guards.hpp').write_text(header+'};\n',encoding='utf8')
env=os.environ.copy()
env['ZIG_GLOBAL_CACHE_DIR']=str(ROOT/'build/zig-global-cache')
env['ZIG_LOCAL_CACHE_DIR']=str(ROOT/'build/zig-local-cache')
zig=ROOT/'.venv/Lib/site-packages/ziglang/zig.exe'
dep=ROOT/'research/third_party/safetyhook-0.6.9'
def run(args,log):
    result=subprocess.run([str(v) for v in args],cwd=ROOT,env=env,capture_output=True,text=True,timeout=240)
    (OUT/log).write_text(result.stdout+result.stderr,encoding='utf8')
    if result.returncode:raise RuntimeError(f'{log} failed: {(result.stdout+result.stderr)[-2500:]}')
flags=[zig,'c++','-std=c++23','-Wall','-Wextra','-Werror','-O2','-I',ROOT/'src/campfire-2850']
test=OUT/'campfire_prepare_tests.exe'
run(flags+[ROOT/'tests/campfire-2850/campfire_prepare_tests.cpp','-o',test],'tests-compile.log')
run([test],'tests-results.txt')
asi=OUT/'CrimsonCampfireRepeatable.asi'
run(flags+['-DZYDIS_STATIC_BUILD','-I',dep,'-I',ROOT/'src/game-2850','-I',OUT,'-shared',
    ROOT/'src/campfire-2850/campfire_repeatable_probe.cpp',ROOT/'build/update-2850/safetyhook.obj',
    ROOT/'build/update-2850/zydis.obj','-lbcrypt','-luser32','-o',asi],'compile.log')
host=ROOT/'build/update-2850/release_load_host.exe'
run([host,asi,5],'wrong-host.txt')
fake=OUT/'CrimsonDesert.exe';shutil.copyfile(host,fake)
run([fake,asi,5],'wrong-hash.txt')
files={'CrimsonCampfireRepeatable.asi':asi.read_bytes(),
       'README.txt':(ROOT/'docs/篝火连续测试06说明.md').read_bytes(),
       'THIRD_PARTY_NOTICES.txt':(ROOT/'THIRD_PARTY_NOTICES.txt').read_bytes()}
target=OUT/'CrimsonCampfireRepeatable-0.6.0-test-DMM.zip'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for name,content in files.items():z.writestr(name,content)
with zipfile.ZipFile(target) as z:
    if z.testzip() or z.namelist()!=list(files):raise ValueError('Invalid archive')
    for name,content in files.items():
        if z.read(name)!=content:raise ValueError('Wrong archive bytes')
sha=hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(f'{sha}  {target.name}\n',encoding='utf8')
record={'version':'0.6.0-test','kind':'native-repeatable-and-wait-investigation','guards':guards,
        'exe_sha256':expected,'actor_creation_api_included':True, 'native_remove_api_included':True, 'releases_after_verified_detachment':True,'game_verified':False,
        'deployed':False,'offline_fault_tests':'passed','wrong_host_and_hash':'passed',
        'package':str(target),'sha256':sha,'asi_sha256':hashlib.sha256(asi.read_bytes()).hexdigest()}
(OUT/'BUILD.json').write_text(json.dumps(record,indent=2),encoding='utf8')
snap=OUT/'source';snap.mkdir(exist_ok=True)
for src in (ROOT/'src/campfire-2850').glob('*.hpp'):shutil.copyfile(src,snap/src.name)
shutil.copyfile(ROOT/'src/campfire-2850/campfire_repeatable_probe.cpp',snap/'campfire_repeatable_probe.cpp')
shutil.copyfile(Path(__file__),snap/Path(__file__).name)
print(json.dumps(record))
