from pathlib import Path
import json,hashlib,zipfile
M=Path(__file__).resolve().parents[1];B=M/'build/star-only-0.3.5-2976';D=M/'research/star-only-0.3.5';R=M.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report=json.loads((D/'DELIVERY.json').read_text('utf8'));p=Path(report['package']);assert sha(p.read_bytes())==report['sha256'];assert Path(str(p)+'.sha256').read_text('utf8').split()[0]==report['sha256']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and len(z.namelist())==34
  for row in report['files']:assert sha(z.read(row['path']))==row['sha256']
  assert z.read('使用说明.txt')==(M/'README.md').read_bytes();assert z.read('HeiLong2.asi')==(B/'HeiLong2.asi').read_bytes();manifest=json.loads(z.read('Resources/manifest.json'));assert manifest['version']=='0.3.5' and manifest['file_count']==27
  assert not any('wyvern' in row['path'] or 'upperaction' in row['path'] or 'skill.staticinfo' in row['path'] for row in manifest['files'])
  for row in manifest['files']:assert sha(z.read('Resources/files/'+row['path']))==row['sha256']
 with zipfile.ZipFile(B/'maintenance-star-only-source.zip') as z:
  assert z.testzip() is None and len(z.namelist())==report['maintenance_items']
  for n,h in report['maintenance_items_sha256'].items():assert sha(z.read(n.replace(chr(92),chr(47))))==h
  for n,h in report['sources'].items():assert sha((M/n).read_bytes())==h and sha(z.read(n.replace(chr(92),chr(47))))==h
  for n in ['tools/build_star_only.py','tools/verify_star_only_resources.py','tools/package_star_only.py','tests/star_only_abi11_fixture.cpp','tests/star_only_policy_tests.cpp','tests/star_only_flight_fixture.cpp']:assert z.read(n)==(M/n).read_bytes()
 assert sha((B/'maintenance-star-only-source.zip').read_bytes())==report['maintenance_sha256'];assert report['damage_multiplier']==100
 current=list((R/'安装包').glob('黑龙2-*.zip'));assert current==[p]
 final={'passed':True,'version':'0.3.5','zip_sha256':report['sha256'],'asi_sha256':report['asi_sha256'],'resources':27,'payload_files':34,'maintenance_items':report['maintenance_items'],'crc_each_sha_manifest_sidecar_current_source_verified':True,'multiplier':100,'Wyvern_all_mod_edits_removed':True,'game_acceptance_pending':True}
 (B/'FINAL-INTEGRITY.json').write_text(json.dumps(final,indent=2),'utf8');(D/'FINAL-INTEGRITY.json').write_text(json.dumps(final,indent=2),'utf8');print(json.dumps(final))
if __name__=='__main__':main()

