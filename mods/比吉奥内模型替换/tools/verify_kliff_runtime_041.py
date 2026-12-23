"""Verify actual resource baseline and unified ZIP; never deploy or mount."""
import sys,zipfile,subprocess,xml.etree.ElementTree as ET
from build_resource_mod import ROOT,load,sha,json_bytes,decode_prefab_binary,walk_is_determined
from build_player_mod import TABLE
from pappt import parse,encode

def main():
 base=ROOT/'build/unified-runtime-0.4.1';record=load(base/'BUILD.json')
 entries={n:(base/n).read_bytes() for n in record['entries']}
 assert all(sha(b)==record['entries'][n] for n,b in entries.items())
 files={n[len('Resources/files/'):]:b for n,b in entries.items() if n.startswith('Resources/files/')}
 assert len(files)==53
 old,groups_old=parse((ROOT/'research/assets'/TABLE).read_bytes());rows,groups=parse(files[TABLE])
 assert rows[:len(old)]==old and groups==groups_old and len(rows)==len(old)+39
 assert encode(rows,groups)==files[TABLE]
 names={r.name:r for r in rows};assert len(names)==len(rows)
 mapping=load(ROOT/'build/actor-runtime/resources/BUILD.json')['mapping']
 assert len(mapping)==39 and len({b for a,b in mapping})==39
 for src,dst in mapping:
  r=names[dst];assert r.parts==names[src].parts
  p='character/bin__/prefab/'+r.folder+'/'+r.name+'.prefab';b=files[p]
  assert walk_is_determined(b);doc=decode_prefab_binary(b)
  assert tuple(o.name for o in doc.objects)==tuple(x[0] for x in r.parts)
  assert len(doc.objects)==2 and all(o.component_type=='SkinnedMeshComponent' for o in doc.objects)
  for s in doc.resource_strings():
   if s.text.endswith('.pac'):assert s.text in files
 for p,b in files.items():
  assert not p.startswith(('character/appearance/','character/descriptors/conditionalpartprefab/'))
  if p.endswith('.pac'):assert b.startswith(b'PAR ')
  if p.endswith('.dds'):assert b.startswith(b'DDS ')
  if p.endswith('.pac_xml'):ET.fromstring('<root>'+b.decode('utf-8-sig')+'</root>')
 assert sum(p.endswith('.dds') for p in files)==9
 assert sum(p.endswith('.pac') for p in files)==2
 assert sum(p.endswith('.pac_xml') for p in files)==2
 oldbase=ROOT/'build/resource-0.2.3'
 assert all(b==(oldbase/'files'/p).read_bytes() for p,b in files.items() if p.endswith(('.pac','.pac_xml','.dds')))
 assert not any(n.lower().endswith(('.zip','.ini')) for n in entries)
 assert {n for n in entries if n.endswith('.asi')}=={'BiJiAoNeiTiHuan.asi'}
 assert 'dmm_pack.json' not in entries and not any(n.startswith('Plugin/') for n in entries)
 prior=load(ROOT/'build/unified-runtime-0.3.1/BUILD.json')
 assert sha(entries['BiJiAoNeiTiHuan.asi'])==sha((ROOT/'build/kliff-runtime-0.4.1/BiJiAoNeiTiHuan.asi').read_bytes())
 assert sha(entries['BiJiAoNeiTiHuan.asi'])!=prior['entries']['BiJiAoNeiTiHuan.asi']
 assert all(sha(b)==prior['entries'][n] for n,b in entries.items() if n.startswith('Resources/'))
 for test in ('registry_reader_test','scope_test'):
  subprocess.run([str(ROOT/'build/kliff-runtime-0.4.1'/(test+'.exe'))],check=True)
 zip_sha=None
 if '--zip' in sys.argv:
  zpath=ROOT/'dist/比吉奥内模型替换-0.4.1-2850-DMM.zip'
  with zipfile.ZipFile(zpath) as z:
   assert z.testzip() is None and set(z.namelist())==set(entries)
   assert all(z.read(n)==b for n,b in entries.items())
  zip_sha=sha(zpath.read_bytes());assert zpath.with_suffix('.zip.sha256').read_text(encoding='utf-8').split()[0]==zip_sha
 report=dict(resources=53,original_rows_preserved=len(old),second_table_preserved=len(groups),replacement_pairs=39,frozen_model_material_icon_bytes_preserved=True,registry_key_layout_test_passed=True,kliff_only_scope_test_passed=True,non_game_host_rejected=record['host_rejection_passed'],nested_zips=0,game_files_written=False,dmm_import_tested=False,game_tested=False,package_sha256=zip_sha)
 out=ROOT/'research/kliff-runtime-0.4.1';out.mkdir(exist_ok=True)
 (out/'VALIDATION.json').write_bytes(json_bytes(report))
 print('PASS: 53 frozen resources; 39 native mappings; registry-key regression; Kliff-only scope; single ZIP; live DMM/game pending')
if __name__=='__main__':main()
