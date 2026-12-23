"""DMM root-layout ASI package and an independent rebuild/source archive."""
import configparser,hashlib,json,shutil,zipfile
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1];VERSION='1.0.3';BUILD=ROOT/f'build/dmm-{VERSION}';DIST=ROOT/'dist';DIST.mkdir(exist_ok=True)
asi=BUILD/'CrimsonSurvival.asi';proof=json.loads((BUILD/'BUILD.json').read_text(encoding='utf-8'))
def digest(data):return hashlib.sha256(data).hexdigest()
assert digest(asi.read_bytes())==proof['asi_sha256'] and len(proof['automatic_load_tests'])==3
pe=pefile.PE(str(asi));assert pe.FILE_HEADER.Machine==0x8664 and pe.FILE_HEADER.Characteristics&0x2000
assert b'CrimsonSurvivalInitializationResult' in [s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
config=(ROOT/'CrimsonSurvival.ini').read_bytes();parsed=configparser.ConfigParser();parsed.read_string(config.decode('ascii'))
assert parsed.sections()==['Features'] and len(parsed['Features'])==6 and all(v=='1' for v in parsed['Features'].values())
package=DIST/f'CrimsonSurvival-{VERSION}-DMM.zip';source=DIST/f'CrimsonSurvival-{VERSION}-Source.zip'
if package.exists() or source.exists():raise FileExistsError('Versioned output exists; do not overwrite released artifacts')
payload={'CrimsonSurvival.asi':asi.read_bytes(),'CrimsonSurvival.ini':config,'THIRD_PARTY_NOTICES.txt':(ROOT/'docs/THIRD_PARTY_NOTICES.txt').read_bytes()}
with zipfile.ZipFile(package,'x',zipfile.ZIP_DEFLATED) as z:
 for name,data in payload.items():z.writestr(name,data)
with zipfile.ZipFile(package) as z:
 assert z.namelist()==list(payload) and z.testzip() is None
 for name,data in payload.items():assert z.read(name)==data
selected={}
for directory in ['src','tests','tools','vendor','docs']:
 for p in (ROOT/directory).rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts and p.suffix not in {'.pyc','.exe','.dll','.asi','.obj','.zip'}:selected[p.relative_to(ROOT).as_posix()]=p.read_bytes()
for name in ['README.md','CrimsonSurvival.ini']:
 selected[name]=(ROOT/name).read_bytes()
for p in (ROOT/'research').iterdir():
 if p.is_file() and p.suffix in {'.md','.json','.txt'}:selected[p.relative_to(ROOT).as_posix()]=p.read_bytes()
for name in ['BUILD.json','compiler-version.txt','retry-tests-result.txt','first-hook-result.txt','near-allocator-result.txt']:
 selected['build-record/'+name]=(BUILD/name).read_bytes()
for folder,files in {'release-1.0.0':['release-validation.json','config-tests-result.txt','launcher-protocol-result.txt'],'protection-trial-v1':['controlled-actor-tests-result.txt','protection-tests-result.txt']}.items():
 for name in files:
  p=ROOT/'build'/folder/name
  if p.exists():selected['build-record/'+folder+'/'+name]=p.read_bytes()
rules=ROOT.parents[1]/'AGENTS.md'
if (ROOT/'PROJECT_RULES.md').exists():rules=ROOT/'PROJECT_RULES.md'
if rules.exists():selected['PROJECT_RULES.md']=rules.read_bytes()
selected['SOURCE_MANIFEST.json']=json.dumps({'version':VERSION,'asi_sha256':proof['asi_sha256'],'excluded':['original game EXE/assets','runtime snapshots','build caches','historical binary packages'],'files':{n:digest(b) for n,b in sorted(selected.items())}},ensure_ascii=False,indent=2).encode('utf-8')
prefix=f'CrimsonSurvival-{VERSION}-Source/'
with zipfile.ZipFile(source,'x',zipfile.ZIP_DEFLATED) as z:
 for name,data in sorted(selected.items()):z.writestr(prefix+name,data)
with zipfile.ZipFile(source) as z:
 assert z.testzip() is None and len(z.namelist())==len(selected)
 for name,data in selected.items():assert z.read(prefix+name)==data
for path in [package,source]:path.with_suffix('.zip.sha256').write_text(digest(path.read_bytes())+'  '+path.name+'\n',encoding='ascii')
shutil.copy2(ROOT/'docs/DMM使用说明.md',DIST/f'CrimsonSurvival-{VERSION}-DMM-使用说明.md')
(BUILD/'PACKAGE.json').write_text(json.dumps({'version':VERSION,'dmm':{'path':str(package),'sha256':digest(package.read_bytes()),'entries':list(payload)},'source':{'path':str(source),'sha256':digest(source.read_bytes()),'files':len(selected)},'deployment_performed':False},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'dmm':str(package),'source':str(source),'source_files':len(selected)},ensure_ascii=False))
