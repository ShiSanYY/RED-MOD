from pathlib import Path
import sys,json,struct,collections,re
m=Path('mods/马上武器安放').resolve();root=m.parents[1];sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'mods/冥想功能/tools'))
import extract_selected as ex
from pamt_readonly import parse_pamt
ex.ROOT=m;wanted={f'character/motion/1_pc/1_phm/00_riding/cd_prh_{family}_01_01_nor_std_weapon_{action}_00.paa' for family in ['lswd','swd'] for action in ['in','out']};manifest={}
index=ex.GAME/'0009/0.pamt'
for e in parse_pamt(index,str(index.parent)):
 if e.path in wanted:
  row={k:str(getattr(e,k)) for k in ['path','paz_file','offset','comp_size','orig_size','flags']};row['group']='0009';manifest[e.path]=ex.extract(row)
assert len(manifest)==4
(m/'research/draw-stow-left/animation-clips.json').write_text(json.dumps(manifest,indent=2))
for k,v in manifest.items():
 d=(m/v['output']).read_bytes();print(Path(k).name,len(d),d[:128].hex())
