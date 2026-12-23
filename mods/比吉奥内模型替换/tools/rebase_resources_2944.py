"""Preserve the current native table and append only the 39 delivered private rows."""
from pathlib import Path
import sys,json,zipfile,hashlib
M=Path(__file__).resolve().parents[1]; ROOT=M.parents[1]
sys.path.insert(0,str(ROOT/'tools/maintenance'))
from resources_2944 import VAULT,GAME,parse_pamt,decrypt,lz4_decompress
from pappt import parse,encode
sha=lambda data:hashlib.sha256(data).hexdigest()
def main():
 path='character/bin__/partprefabtable.pappt'; group='0009'
 index=VAULT/'files'/group/'0.pamt'
 vault=json.loads((VAULT/'manifest.json').read_text('utf8'))
 assert sha(index.read_bytes())==next(r['sha256'] for r in vault['files'] if r['rel']=='0009/0.pamt')
 entries={e.path:e for e in parse_pamt(index,GAME/group)}; e=entries[path]
 archive=VAULT/'files'/group/Path(e.paz_file).name
 if not archive.exists():archive=Path(e.paz_file)
 with archive.open('rb') as f:f.seek(e.offset);data=f.read(e.comp_size)
 assert len(data)==e.comp_size and max(e.comp_size,e.orig_size)<16*1024*1024
 if e.flags>>20==3:data=decrypt(data,Path(path).name)
 else:assert e.flags>>20==0
 if e.comp_size!=e.orig_size:
  assert (e.flags>>16)&15==2;data=lz4_decompress(data,e.orig_size)
 assert len(data)==e.orig_size
 current,groups=parse(data);assert encode(current,groups)==data
 original,oldgroups=parse((M/'research/assets'/path).read_bytes())
 package=M/'dist/比吉奥内模型替换-0.6.5-2850-DMM.zip'
 out=M/'build/game-2944/Resources'; evidence=M/'research/update-2944'
 with zipfile.ZipFile(package) as z:
  prior,priorgroups=parse(z.read('Resources/files/'+path))
  assert prior[:len(original)]==original and priorgroups==oldgroups
  additions=prior[len(original):];assert len(additions)==39
  names={r.name for r in current}
  assert all(r.name.startswith('bjan') and r.name not in names for r in additions)
  for name in z.namelist():
   if name.startswith('Resources/') and not name.endswith('/'):
    dest=out/name.removeprefix('Resources/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
 patched=encode(current+additions,groups)
 assert parse(patched)==(current+additions,groups)
 (out/'files'/path).write_bytes(patched)
 native=evidence/'assets'/group/path;native.parent.mkdir(parents=True,exist_ok=True);native.write_bytes(data)
 manifest=json.loads((out/'manifest.json').read_text('utf8'))
 manifest.update(version='0.6.6',game_build='1.0.0.2944')
 for row in manifest['files']:
  payload=(out/'files'/row['path']).read_bytes();row.update(size=len(payload),sha256=sha(payload))
 (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 report={'native_rows':len(current),'native_groups':len(groups),'added_rows':len(additions),'all_native_rows_and_groups_preserved':True,'native_sha256':sha(data),'patched_sha256':sha(patched),'prior_package_sha256':sha(package.read_bytes()),'private_assets_preserved':True,'gameplay_verified':False}
 (evidence/'RESOURCE-REBASE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(report)
if __name__=='__main__':main()
