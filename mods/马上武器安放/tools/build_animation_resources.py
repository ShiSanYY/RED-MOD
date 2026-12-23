"""Build two exact current-game riding animation overrides; keep charts/events untouched."""
from pathlib import Path
import json,hashlib,zipfile
m=Path(__file__).resolve().parents[1];root=m.parents[1];sha=lambda b:hashlib.sha256(b).hexdigest()
clips=json.loads((m/'research/draw-stow-left/animation-clips.json').read_text());out=m/'build/0.2.1/Resources';rows=[];evidence=[]
for action in ['in','out']:
 source=f'character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_{action}_00.paa'
 donor=source.replace('cd_prh_lswd_','cd_prh_swd_');original=(m/clips[source]['output']).read_bytes();data=(m/clips[donor]['output']).read_bytes()
 assert sha(original)==clips[source]['decoded_sha256'] and sha(data)==clips[donor]['decoded_sha256']
 assert original[:14]==data[:14] and original[:4]==b'PAR ' and original!=data
 target=out/'files'/source;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 rows.append({'path':source,'package_group':'0009','format':'paa','size':len(data),'sha256':sha(data)})
 evidence.append({'source':source,'donor':donor,'source_sha256':sha(original),'donor_sha256':sha(data),'method':'Exact donor bytes; no chart, events, condition or resource index edits'})
manifest={'format':'v1','schema_version':1,'kind':'mesh_loose_mod','game':'Crimson Desert','name':'马上武器安放-骑乘腰间拔收','version':'0.2.1','description':'仅替换克里夫两段骑乘双手剑拔收资源，使用当前构建原生单手剑对应动作。','files_root':'files','files_dir':'files','manager_targets':['dmm'],'new_paths':[],'game_build':'1.0.0.2850','file_count':2,'files':rows}
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
# Check actual current delivered package contents, including mixed resource/ASI packages.
collisions=[];scanned=[]
for mod in (root/'mods').iterdir():
 for zpath in (mod/'dist').glob('*.zip'):
  with zipfile.ZipFile(zpath) as z:
   paths={n.split('files/',1)[-1] for n in z.namelist() if 'files/' in n}
   overlap=paths&{x['path'] for x in rows}
   if overlap:collisions.append({'package':str(zpath),'paths':sorted(overlap)})
  scanned.append({'path':str(zpath.relative_to(root)),'sha256':sha(zpath.read_bytes())})
assert not collisions
report={'pairs':evidence,'resource_collisions':collisions,'scanned':scanned,'mounted_only':True,'on_foot_unchanged':True,'game_files_written':False,'gameplay_verified':False,'timing_limit':'Original secondary attachment event timing retained; donor draw/stow duration differs. Hand/model synchronization requires game verification.'}
(m/'research/draw-stow-left/ANIMATION-020.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('PASS two exact native donor resources, manifest hashes, no collision with current',len(scanned),'packages')
