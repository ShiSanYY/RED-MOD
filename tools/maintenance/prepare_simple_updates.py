from audit_update import *
import shutil
NEW_HASH='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
 for n in ['火枪免装弹','取消收武器警惕状态']:
  mod=ROOT/'mods'/n;report=mod/'research/update-2850';mapping={}
  for k,v in json.loads((report/'static-audit.json').read_text('utf8'))['code_candidates'].items():
   assert len(v['candidate_rvas'])==1;mapping[int(k,16)]=int(v['candidate_rvas'][0],16)
  for k,v in json.loads((report/'data-map.json').read_text('utf8')).items():
   assert len(v['candidates'])==1;mapping[int(k,16)]=int(v['candidates'][0],16)
  flows=json.loads((report/'flow-comparison.json').read_text('utf8'))
  assert all(not f['differences'] and not f['limited'] for f in flows)
  resources=json.loads((report/'resources.json').read_text('utf8'))
  assert all(a['same'] for a in resources['assets'])
  dest=mod/'src/game-2850';dest.mkdir(exist_ok=True)
  def adapt(s):
   for a,b in mapping.items():s=s.replace(old.get_data(a,32).hex(),new.get_data(b,32).hex())
   s=re.sub(r'\b0x[0-9a-fA-F]+\b',lambda m:hex(mapping.get(int(m[0],16),int(m[0],16))),s)
   digest=','.join('0x'+NEW_HASH[i:i+2] for i in range(0,64,2))
   s=re.sub(r'constexpr UCHAR expected\[\]\s*=\s*\{[^}]+\}', 'constexpr UCHAR expected[]={'+digest+'}',s)
   return s
  for p,s in closure(mod,ENTRIES[n]).items():
   (dest/p.name).write_text(adapt(s),encoding='utf8')
  assembly=mod/('src/native_bridge.S' if n=='火枪免装弹' else 'src/release/native_bridge.S')
  shutil.copyfile(assembly,dest/'native_bridge.S')
  tests=mod/'tests/game-2850';tests.mkdir(exist_ok=True)
  names=['release_tests.cpp','bridge_fixture.S'] if n=='火枪免装弹' else ['bridge_tests.cpp','release_policy_tests.cpp','bridge_fixture.S']
  for name in names:
   s=adapt((mod/'tests'/name).read_text('utf8')).replace('../src/firearm_release.cpp','../../src/game-2850/firearm_release.cpp')
   (tests/name).write_text(s,encoding='utf8')
  (report/'applied-map.json').write_text(json.dumps({hex(k):hex(v) for k,v in mapping.items()},indent=2),encoding='utf8')
  print(n,'prepared isolated updated source',flush=True)
if __name__=='__main__':main()
