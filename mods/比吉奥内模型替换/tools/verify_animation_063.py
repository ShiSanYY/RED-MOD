"""Verify actual resource baseline and unified ZIP; never deploy or mount."""
import sys,zipfile,subprocess
from build_resource_mod import ROOT,load,sha,json_bytes,decode_prefab_binary,walk_is_determined
from build_player_mod import TABLE
from prepare_animation_063 import sockets
from build_resource_mod import rewrite_paths
from pappt import parse,encode

def main():
 base=ROOT/'build/animation-bundle-0.6.3';record=load(base/'BUILD.json')
 entries={n:(base/n).read_bytes() for n in record['entries']}
 assert all(sha(b)==record['entries'][n] for n,b in entries.items())
 files={n[len('Resources/files/'):]:b for n,b in entries.items() if n.startswith('Resources/files/')}
 assert len(files)==49
 previous=ROOT/'build/visione-runtime-0.6.1/resources/files'
 assert all(b==(previous/p).read_bytes() for p,b in files.items() if p!=TABLE and not p.endswith(".prefab"))
 old,groups_old=parse((ROOT/'research/assets'/TABLE).read_bytes());rows,groups=parse(files[TABLE])
 assert rows[:len(old)]==old and groups==groups_old and len(rows)==len(old)+39
 assert encode(rows,groups)==files[TABLE]
 names={r.name:r for r in rows};assert len(names)==len(rows)
 mapping=load(ROOT/'build/visione-runtime-0.6.2/resources/BUILD.json')['mapping']
 assert len(mapping)==39 and len({a for a,b in mapping})==len({b for a,b in mapping})==39
 assert all('0451' not in source and '0451' not in target for source,target in mapping)
 source_model='character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/cd_m0001_00_skullknight_hel_0003.pac'
 source_acc='character/model/2_mon/cd_m0001_00_twofeet/cd_m0001_00_skullknight/cd_m0001_00_skullknight_hel_0003_01.pac'
 frozen=ROOT/'build/frozen-input/assets'
 assert (frozen/source_model).is_file() and (frozen/source_acc).is_file()
 for src,dst in mapping:
  r=names[dst];assert r.parts==names[src].parts
  p='character/bin__/prefab/'+r.folder+'/'+r.name+'.prefab';b=files[p]
  assert walk_is_determined(b);doc=decode_prefab_binary(b)
  assert tuple(o.name for o in doc.objects)==tuple(x[0] for x in r.parts)
  assert len(doc.objects)==len(r.parts) and all(o.component_type=='SkinnedMeshComponent' for o in doc.objects)
  resources={s.text for s in doc.resource_strings() if s.text.endswith('.pac')}
  assert resources and resources <= {source_model,source_acc}
  assert not any('bjan_frozen_helmet' in s.text for s in doc.resource_strings())
  original_path=next((ROOT/'research/assets/character/bin__/prefab').rglob(src+'.prefab'))
  assert sockets(b)==sockets(original_path.read_bytes())
  prior_bytes=(previous/p).read_bytes()
  assert rewrite_paths(b,{sockets(b)[0]:sockets(prior_bytes)[0]})==prior_bytes
 for p,b in files.items():
  assert not p.startswith(('character/appearance/','character/descriptors/conditionalpartprefab/'))
  if p.endswith('.pac'):assert b.startswith(b'PAR ')
  if p.endswith('.dds'):assert b.startswith(b'DDS ')
 assert sum(p.endswith('.dds') for p in files)==9
 assert sum(p.endswith('.pac') for p in files)==0
 assert sum(p.endswith('.pac_xml') for p in files)==0
 oldbase=ROOT/'build/resource-0.2.3'
 assert all(b==(oldbase/'files'/p).read_bytes() for p,b in files.items() if p.endswith(('.pac','.pac_xml','.dds')) and (oldbase/'files'/p).exists())
 src='cd_phm_00_hel_00_0354_c';dst='bjan_cd_phm_00_hel_00_0354_c_bjanhelm'
 assert [src,dst] in mapping
 assert all('0451' not in p for p in files)
 assert any(row.name=='cd_phm_00_hel_00_0451_dd' for row in old)
 assert not any(row.name=='bjan_cd_phm_00_hel_00_0451_dd_bjanhelm' for row in rows)
 assert files['ui/texture/icon/itemicon_prefab_cd_phm_00_hel_00_0354_c.dds'].startswith(b'DDS ')
 assert not any(n.lower().endswith(('.zip','.ini')) for n in entries)
 assert {n for n in entries if n.endswith('.asi')}=={'BiJiAoNeiTiHuan.asi'}
 assert 'dmm_pack.json' not in entries and not any(n.startswith('Plugin/') for n in entries)
 prior=load(ROOT/'build/unified-runtime-0.3.1/BUILD.json')
 assert sha(entries['BiJiAoNeiTiHuan.asi'])==sha((ROOT/'build/animation-0.6.3/BiJiAoNeiTiHuan.asi').read_bytes())
 assert sha(entries['BiJiAoNeiTiHuan.asi'])!=prior['entries']['BiJiAoNeiTiHuan.asi']
 assert all(sha(b)==prior['entries'][n] for n,b in entries.items() if n.startswith('Resources/files/') and n in prior['entries'] and not n.endswith(('partprefabtable.pappt','.prefab')))
 for test in ('registry_reader_test','scope_test','record_slots_test'):
  subprocess.run([str(ROOT/'build/animation-0.6.3'/(test+'.exe'))],check=True)
 zip_sha=None
 if '--zip' in sys.argv:
  zpath=ROOT/'dist/比吉奥内模型替换-0.6.3-2850-DMM.zip'
  with zipfile.ZipFile(zpath) as z:
   assert z.testzip() is None and set(z.namelist())==set(entries)
   assert all(z.read(n)==b for n,b in entries.items())
  zip_sha=sha(zpath.read_bytes());assert zpath.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()[0]==zip_sha
 report=dict(resources=49,original_rows_preserved=len(old),second_table_preserved=len(groups),replacement_pairs=39,actual_visione_item_id=2271,unrelated_item_id=5747,unrelated_0451_untouched=True,private_model_assets_removed=True,original_source_model_paths_used=True,fixed_dye_preserved=False,unknown_scope_probe_read_only=True,registry_key_layout_test_passed=True,three_protagonist_scope_test_passed=True,non_game_host_rejected=record['host_rejection_passed'],nested_zips=0,game_files_written=False,dmm_import_tested=False,game_tested=False,animation_attach_hook_added=True,correct_list_strides_tested=True,memory_transition_game_verified=False,face_shadow_cause_confirmed=False,original_socket_contracts_restored=39,package_sha256=zip_sha)
 out=ROOT/'research/animation-0.6.3';out.mkdir(exist_ok=True)
 (out/'VALIDATION.json').write_bytes(json_bytes(report))
 print('PASS: unrelated 0451 excluded; 49 resources; 39 native mappings; animation attach + correct record strides; visual test pending')
if __name__=='__main__':main()
