from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'mods/背部盾牌隐藏';out=ROOT/'archive';out.mkdir(exist_ok=True)
target=out/'已取消-背部盾牌隐藏-研究.zip';files=[]
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(source.rglob('*')):
  if p.is_symlink():raise ValueError('Link refused')
  if not p.is_file() or 'build' in p.relative_to(source).parts:continue
  data=p.read_bytes();name=p.relative_to(source).as_posix();z.writestr(name,data)
  files.append({'path':name,'sha256':hashlib.sha256(data).hexdigest()})
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for f in files:assert hashlib.sha256(z.read(f['path'])).hexdigest()==f['sha256']
(out/'已取消-背部盾牌隐藏-校验.json').write_text(json.dumps({'archive_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'files':files,'excluded':'build: cancelled, rebuildable candidate binaries and caches'},ensure_ascii=False,indent=2),encoding='utf8')
print('Cancelled research archived and verified:',len(files),'files')
