"""Read one clean current asset into its Mod research directory."""
from resources_2944 import *
def extract(mod,group,path):
 idx=VAULT/'files'/group/'0.pamt';manifest=json.loads((VAULT/'manifest.json').read_text('utf8'))
 assert sha(idx.read_bytes())==next(r['sha256'] for r in manifest['files'] if r['rel']==group+'/0.pamt')
 e=next(e for e in parse_pamt(idx,GAME/group) if e.path==path)
 archive=VAULT/'files'/group/Path(e.paz_file).name
 if not archive.exists():archive=Path(e.paz_file)
 assert max(e.comp_size,e.orig_size)<64*1024*1024
 with archive.open('rb') as f:f.seek(e.offset);data=f.read(e.comp_size)
 assert len(data)==e.comp_size
 if e.flags>>20==3:data=decrypt(data,Path(path).name)
 else:assert e.flags>>20==0
 if e.comp_size!=e.orig_size:
  assert (e.flags>>16)&15==2;data=lz4_decompress(data,e.orig_size)
 assert len(data)==e.orig_size
 dest=ROOT/'mods'/mod/'research/update-2944/assets'/group/path
 dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 return data
