"""Create isolated 2850 candidate sources; retain 2760 source and packages."""
from audit_update import *
from prepare_simple_updates import NEW_HASH
def main():
 mod=ROOT/'mods/冥想功能';folder=mod/'research/update-2850'
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True);mapping={}
 for k,v in json.loads((folder/'static-audit.json').read_text('utf8'))['code_candidates'].items():
  if len(v['candidate_rvas'])==1:mapping[int(k,16)]=int(v['candidate_rvas'][0],16)
 for name in ['extra-flow.json','protected-flow.json']:
  for r in json.loads((folder/name).read_text('utf8')):
   if 'new' in r:mapping[int(r['old'],16)]=int(r['new'],16)
 for k,v in json.loads((folder/'data-map.json').read_text('utf8')).items():
  if len(v['candidates'])==1:mapping[int(k,16)]=int(v['candidates'][0],16)
 # Additional proofs: full 62-instruction opacity comparison; leaf table
 # has both previously mapped tick (+0x18) and query (+0x38) methods.
 opacity=json.loads((folder/'opacity-flow.json').read_text());assert opacity['instructions']==62 and not opacity['differences']
 mapping.update({0x2cb9220:0x2cbb2d0,0x5a46c28:0x5a49ef0,0x6c2e620:0x6c328b0,
                 0x8ebf03c:0x8de0273,0x8ebf055:0x8de028c,0x16f1f000:new.OPTIONAL_HEADER.SizeOfImage})
 # Runtime cross-check of the exact menu callback and the region registry.
 live=json.loads((folder/'live-state.json').read_text('utf8'))
 for s in live['samples']:
  assert s['actor_stable'] and s['world_stable'] and s['clock_owner_matches'] and s['registry_count']==8 and s['clock_override']==0
  assert len(s['menu_candidates'])==1 and s['menu_candidates'][0]['offset']=='0x8d0' and s['menu_candidates'][0]['listener_rva']=='0xcff780'
 # Exact new caller: bool true, service+0x8d0, calls the mapped bool emitter,
 # returns at 0x8de028c. This is not a guessed constant shift.
 assert new.get_data(0x8de027e,9)==bytes.fromhex('b201488b89d0080000')
 signatures={}
 for a,b in mapping.items():
  if a>=0x16f1f000:continue
  prior=old.get_data(a,32).hex();current=new.get_data(b,32).hex()
  if prior in signatures and signatures[prior]!=current:
   # Shared short prefixes must be handled at each named site if they change.
   if prior!=current:raise ValueError('Conflicting shared prefix '+hex(a))
  signatures[prior]=current
 def adapt(s):
  # Generated native-input byte arrays retain their precise bounded length.
  def array(m):
   length=int(m[1]);rva=int(m[4],16)
   assert rva in mapping
   values=','.join(hex(v) for v in new.get_data(mapping[rva],length))
   return m[0].replace(m[2],values,1)
  s=re.sub(r'constexpr std::array<unsigned char,(\d+)> expected\{([^}]+)\};(.*?)base\+(0x[0-9a-fA-F]+)',array,s,flags=re.S)
  s=re.sub(r'"([0-9a-f]{64})"',lambda m:'"'+signatures.get(m[1],m[1])+'"',s)
  s=re.sub(r'\b0x[0-9a-fA-F]+\b',lambda m:hex(mapping.get(int(m[0],16),int(m[0],16))),s)
  digest=','.join('0x'+NEW_HASH[i:i+2] for i in range(0,64,2))
  s=re.sub(r'constexpr UCHAR expected\[\]\s*=\s*\{[^}]+\}', 'constexpr UCHAR expected[]={'+digest+'}',s)
  # Confirmed service layout change, limited to the existing menu event uses.
  s=s.replace('service+0x8c8','service+0x8d0')
  s=s.replace('0x50dc000','0x50df000').replace('0x50db000','0x50de000')
  return s
 dest=mod/'src/game-2850';dest.mkdir(exist_ok=True)
 sources=closure(mod,ENTRIES['冥想功能'])
 # Include test-only headers and the independent assembly thunk as well.
 for p in (mod/'src').iterdir():
  if p.is_file() and p.suffix in ['.hpp','.S']:sources.setdefault(p,p.read_text('utf-8-sig'))
 for p,s in sources.items():
  if p.name in ['meditation_controls.hpp','config.hpp']:s=s.replace('0x76','0x7a').replace('F7','F11')
  if p.name=='sequence_full_trial_runtime.cpp':s=s.replace('L"0x76"','L"0x7a"')
  if p.name=='sequence_speed.inl':
   s=re.sub(r'const std::uint8_t expected\[\]=\{[^}]+\};','const std::uint8_t expected[]={'+','.join(hex(v) for v in new.get_data(mapping[0x20eaa50],5))+'};',s)
  (dest/p.name).write_text(adapt(s),encoding='utf8')
 tests=mod/'tests/game-2850';tests.mkdir(exist_ok=True)
 for p in (mod/'tests').iterdir():
  if p.is_file() and p.suffix in ['.cpp','.hpp','.S']:
   s=adapt(p.read_text('utf-8-sig')).replace('../src/','../../src/game-2850/')
   if p.name in ['meditation_controls_tests.cpp','controller_tests.cpp']:s=s.replace('0x76','0x7a').replace('118','122').replace('F7','F11')
   if p.name=='sequence_lantern_api_tests.cpp':s=s.replace('0x6c2a000','0x6c2e000').replace('0x5a7e000','0x5a81000').replace('0x6c29000','0x6c2d000')
   # Synthetic menu service fixtures use the same proven field relocation.
   if p.name=='sequence_menu_return_tests.cpp':s=s.replace('0x8c8','0x8d0')
   (tests/p.name).write_text(s,encoding='utf8')
 build=(mod/'tools/build_release.ps1').read_text('utf-8-sig')
 build=build.replace("'release-1.2.0-rc4'","'update-2850'").replace("'src/","'src/game-2850/").replace("'src'","'src/game-2850'")
 build=build.replace("'tests/","'tests/game-2850/").replace("'1.2.0-rc4'","'1.2.1'").replace('1.0.0.2760','1.0.0.2850').replace('4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454',NEW_HASH)
 build=build.replace('prepare_equipment_enable_test.py','prepare_equipment_enable_test_update2850.py')
 build=build.replace('verify_release.py','verify_update_2850.py')
 build=build.replace('$out = Join-Path $buildRoot $OutputFolder',"$out = Join-Path $buildRoot $OutputFolder\nif (Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')) { throw 'Published candidate must not be overwritten; choose a new OutputFolder' }")
 for field in ['environment_game_verified','shadow_game_verified','equipment_game_verified']:
  build=build.replace(field+'=$true',field+'=$false')
 build=build.replace("game_visual_acceptance='V10 4x accepted with requested NPC increase; final 8x ASI not loaded into game'","game_visual_acceptance='2850 candidate: no injection or gameplay validation; historical 2760 acceptance is not new-version acceptance'")
 (mod/'tools/build_update_2850.ps1').write_text(build,encoding='utf8')
 verify=(mod/'tools/verify_release.py').read_text('utf8').replace('(118,32)','(122,32)')
 (mod/'tools/verify_update_2850.py').write_text(verify,encoding='utf8')
 fixture=(mod/'tools/prepare_equipment_enable_test.py').read_text('utf8')
 fixture=fixture.replace("root/'research/binary_copy/CrimsonDesert.exe'","Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')")
 fixture=fixture.replace("json.loads((root/'research/executable_inspection.json').read_text())['sha256']",repr(NEW_HASH)).replace('0x3f6360','0x3f6980').replace('0x3f6481','0x3f6aa1')
 (mod/'tools/prepare_equipment_enable_test_update2850.py').write_text(fixture,encoding='utf8')
 (folder/'applied-map.json').write_text(json.dumps({hex(k):hex(v) for k,v in sorted(mapping.items())},indent=2),encoding='utf8')
 (folder/'field-changes.json').write_text(json.dumps({'menu_service_event':{'old':'0x8c8','new':'0x8d0','proof':'three read-only live samples + new cleanup call disassembly'},'registry':'neighbor references plus three live field/record samples','gameplay_verified':False},indent=2),encoding='utf8')
 print('Meditation candidate source prepared;',len(mapping),'mapped addresses; menu field updated')
if __name__=='__main__':main()
