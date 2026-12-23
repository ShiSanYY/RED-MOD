"""Build/test/package diagnostic 0.2 only in this project; never deploy."""
import hashlib,json,os,re,shutil,subprocess,zipfile
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/campfire-probe-0.2.0'
SRC=ROOT/'src/campfire-probe-0.2.0/campfire_probe.cpp'
if (OUT/'PUBLISHED.json').exists():raise ValueError('Do not overwrite published diagnostic')
OUT.mkdir(parents=True,exist_ok=True)
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
sha=hashlib.sha256(data).hexdigest()
if sha!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong game build')
pe=pefile.PE(data=data,fast_load=True);source=SRC.read_text(encoding='utf8');guards=[]
for name,rva in [('expected',0x857970),('instant_expected',0x26e2930)]:
    literal=re.search(r'constexpr unsigned char '+name+r'\[\]=\{([^}]+)\}',source).group(1)
    expected=bytes(int(x,16) for x in literal.split(','))
    if pe.get_data(rva,len(expected))!=expected:raise ValueError(f'Wrong code guard: {name}')
    guards.append({'rva':hex(rva),'bytes':expected.hex(),'matched':True})
(OUT/'static-guards.json').write_text(json.dumps({'exe_sha256':sha,'guards':guards},indent=2),encoding='utf8')
dep=ROOT/'research/third_party/safetyhook-0.6.9';zig=ROOT/'.venv/Lib/site-packages/ziglang/zig.exe'
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(ROOT/'build/zig-global-cache');env['ZIG_LOCAL_CACHE_DIR']=str(ROOT/'build/zig-local-cache')
asi=OUT/'CrimsonCampfireProbe.asi'
cmd=[str(zig),'c++','-std=c++23','-Wall','-Wextra','-Werror','-O2','-DZYDIS_STATIC_BUILD',
     '-I',str(dep),'-I',str(ROOT/'src/game-2850'),'-shared',str(SRC),
     str(ROOT/'build/update-2850/safetyhook.obj'),str(ROOT/'build/update-2850/zydis.obj'),'-lbcrypt','-luser32','-o',str(asi)]
def run(cmd,name):
    result=subprocess.run([str(x) for x in cmd],cwd=ROOT,env=env,capture_output=True,text=True,timeout=180)
    (OUT/name).write_text(result.stdout+result.stderr,encoding='utf8')
    if result.returncode:raise RuntimeError(f'{name} failed; inspect log')
run(cmd,'compile.log')
host=ROOT/'build/update-2850/release_load_host.exe'
run([host,asi,'5'],'wrong-host.txt')
fake=OUT/'CrimsonDesert.exe';shutil.copyfile(host,fake)
run([fake,asi,'5'],'wrong-hash.txt')
binary=asi.read_bytes()
files={'CrimsonCampfireProbe.asi':binary,'README.txt':(ROOT/'docs/篝火诊断包02说明.md').read_bytes(),
       'THIRD_PARTY_NOTICES.txt':(ROOT/'THIRD_PARTY_NOTICES.txt').read_bytes()}
target=ROOT/'dist/诊断/冥想篝火-创建参数诊断-0.2.0-DMM.zip';target.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
    for name,content in files.items():z.writestr(name,content)
with zipfile.ZipFile(target) as z:
    if z.testzip() is not None or z.namelist()!=list(files):raise ValueError('Bad zip')
    for name,content in files.items():
        if z.read(name)!=content:raise ValueError('Package byte mismatch')
digest=hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix('.zip.sha256').write_text(f'{digest}  {target.name}\n',encoding='utf8')
record={'version':'0.2.0','diagnostic_only':True,'gameplay_verified':False,'native_creation_called_by_mod':False,
        'guard_tests':'passed','static_guards':guards,'package':str(target),'sha256':digest,
        'asi_sha256':hashlib.sha256(binary).hexdigest(),
        'source_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest()}
(OUT/'BUILD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'PUBLISHED.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(record,ensure_ascii=False))
