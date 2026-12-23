from pathlib import Path
import importlib.util,json,hashlib,contextlib,io,zipfile
m=Path(__file__).resolve().parents[1];root=m.parents[1];s=importlib.util.spec_from_file_location('packager',root/'tools/maintenance/repackage_pinyin.py');pkg=importlib.util.module_from_spec(s);s.loader.exec_module(pkg);sha=lambda x:hashlib.sha256(x).hexdigest();passed=[]
for case in ['root-only','mixed','traversal','unknown-tree','missing-manifest-entry','duplicate-resource','wrong-size']:
 pkg.ROOT=(m/'build/0.2.0/packager-fixtures'/case).resolve();assert pkg.ROOT.is_relative_to(m.resolve());mod=pkg.ROOT/'mods/fixture';b=mod/'build/pinyin-release';payload=b/'payload';payload.mkdir(parents=True,exist_ok=True)
 entries={'Fixture.asi':b'MZfixture','Fixture.ini':b'[test]'}
 if case!='root-only':
  item={'path':'character/motion/test.paa','size':3,'sha256':sha(b'PAR')};manifest={'files_root':'files','game_build':'1.0.0.2850','file_count':1,'files':[item]}
  if case=='missing-manifest-entry':manifest['files']=[];manifest['file_count']=0
  if case=='duplicate-resource':manifest['files']=[item,item];manifest['file_count']=2
  if case=='wrong-size':item['size']=4
  entries.update({'Resources/manifest.json':json.dumps(manifest).encode(),'Resources/files/character/motion/test.paa':b'PAR'})
 for n,v in entries.items():p=payload/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 hashes={n:sha(v) for n,v in entries.items()}
 if case=='traversal':hashes['../escape']=sha(b'')
 if case=='unknown-tree':hashes['Other/file']=sha(b'')
 record={'status':'test; gameplay verification pending','version':'test','asi_sha256':sha(entries['Fixture.asi']),'sources':{},'tests':{}};rp=mod/'build/BUILD.json';rp.write_text(json.dumps(record))
 (b/'INPUT.json').write_text(json.dumps({'status':'test candidate','build_record':'build/BUILD.json','entries':hashes,'asi_name':'Fixture.asi','name':'fixture','version':'test'}))
 try:
  with contextlib.redirect_stdout(io.StringIO()):pkg.package_verified_test('fixture')
 except AssertionError:assert case not in ['root-only','mixed'];passed.append(case+': rejected')
 else:
  assert case in ['root-only','mixed'];z=next((mod/'build/test-delivery').glob('*.zip'))
  with zipfile.ZipFile(z) as f:assert f.testzip() is None and set(f.namelist())==set(entries)
  passed.append(case+': passed')
text='\n'.join(passed);(m/'build/0.2.0/packaging-regression.log').write_text(text);print(text)
