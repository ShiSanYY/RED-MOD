from pathlib import Path
import sys,json
m=Path('mods/马上武器安放').resolve();root=m.parents[1];sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'mods/火枪免装弹/tools'));sys.path.insert(0,str(root/'mods/冥想功能/tools'))
import extract_selected as ex
from pamt_readonly import parse_pamt
ex.ROOT=m
wanted=['ride_weapon_twohandsword_upper','ride_weapon_upper','twohandsword_upper','sword_upper','basic_upper_weaponin','ride_upper']
index=ex.GAME/'0010/0.pamt';manifest={}
for e in parse_pamt(index,str(index.parent)):
 if e.path in [f'actionchart/bin__/upperaction/1_pc/1_phm/{x}.paac' for x in wanted]:
  row={k:str(getattr(e,k)) for k in ['path','paz_file','offset','comp_size','orig_size','flags']};row['group']='0010';manifest[e.path]=ex.extract(row)
(m/'research/animation-extraction.json').write_text(json.dumps(manifest,indent=2),encoding='utf8');print('extracted',len(manifest))
