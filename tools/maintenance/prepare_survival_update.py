from audit_update import *
from prepare_simple_updates import NEW_HASH
import struct
def main():
 n='无限生存与风雨项链零冷却';mod=ROOT/'mods'/n;report=mod/'research/update-2850'
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True);mapping={}
 for k,v in json.loads((report/'static-audit.json').read_text('utf8'))['code_candidates'].items():
  if len(v['candidate_rvas'])==1:mapping[int(k,16)]=int(v['candidate_rvas'][0],16)
 for k,v in json.loads((report/'data-map.json').read_text('utf8')).items():
  assert len(v['candidates'])==1;mapping[int(k,16)]=int(v['candidates'][0],16)
 for r in json.loads((report/'extra-flow.json').read_text('utf8')):
  assert not r['differences'] and not r['stops'];mapping[int(r['old'],16)]=int(r['new'],16)
 # Commit entry preserves all arguments and the 6-byte hook span. Its first
 # 21 compared instructions retain the same resource layout/clamping logic.
 r=json.loads((report/'protected-flow.json').read_text('utf8'))[0]
 assert r['old']=='0xc4e6a8b' and r['new']=='0xc45bacb' and r['instructions']==21
 assert old.get_data(0xc4e6a8b,6)==new.get_data(0xc45bacb,6)==bytes.fromhex('535556574156')
 # First difference is an encoded zero in 2760 versus literal zero in 2850.
 constant=struct.unpack('<I',old.get_data(0xc4e6ac9-0x2f84665,4))[0]
 assert (constant-0x8b4dd8af)&0xffffffff==0
 mapping[0xc4e6a8b]=0xc45bacb
 assert all(a['same'] for a in json.loads((report/'resources.json').read_text('utf8'))['assets'])
 def adapt(s):
  s=re.sub(r'\b0x[0-9a-fA-F]+\b',lambda m:hex(mapping.get(int(m[0],16),int(m[0],16))),s)
  digest=','.join('0x'+NEW_HASH[i:i+2] for i in range(0,64,2))
  return re.sub(r'constexpr UCHAR expected\[\]\s*=\s*\{[^}]+\}', 'constexpr UCHAR expected[]={'+digest+'}',s)
 dest=mod/'src/game-2850';dest.mkdir(exist_ok=True)
 for p,s in closure(mod,ENTRIES[n]).items():(dest/p.name).write_text(adapt(s),encoding='utf8')
 sites=[]
 for a,length in [(0x1718145,5),(0x1703745,8),(0x234eb40,5),(0x234ec10,5),(0x171e4c0,5)]:
  b=mapping[a];sites.append('{'+hex(b)+','+str(length)+',{'+','.join(hex(v) for v in new.get_data(b,length))+'}},')
 (dest/'protection_sites.hpp').write_text('#pragma once\n#include <cstdint>\nnamespace survival {\nstruct ProtectionSite {std::uintptr_t rva;unsigned size;unsigned char bytes[16];};\ninline constexpr ProtectionSite protection_sites[]={\n'+'\n'.join(sites)+'\n};\n}\n',encoding='utf8')
 tests=mod/'tests/game-2850';tests.mkdir(exist_ok=True)
 for p in (mod/'tests').iterdir():
  if p.suffix not in ['.cpp','.S','.hpp']:continue
  (tests/p.name).write_text(adapt(p.read_text('utf8')).replace('../src/','../../src/game-2850/'),encoding='utf8')
 (dest/'startup_retry.hpp').write_text((mod/'src/startup_retry.hpp').read_text('utf8'),encoding='utf8')
 script=(mod/'tools/build_dmm.ps1').read_text('utf8').replace('build/dmm-1.0.3','build/update-2850').replace("'src/","'src/game-2850/").replace("'src'","'src/game-2850'").replace("'tests/","'tests/game-2850/")
 script=script.replace("$out=Join-Path $modRoot 'build/update-2850'","$out=Join-Path $modRoot 'build/update-2850'\nif(Test-Path -LiteralPath (Join-Path $out 'PUBLISHED.json')){throw 'Published candidate must not be overwritten; choose a new build directory'}")
 (mod/'tools/build_update_2850.ps1').write_text(script,encoding='utf8')
 verify=(mod/'tools/verify_dmm.py').read_text('utf8').replace('build/dmm-1.0.3','build/update-2850').replace("'1.0.3'","'1.0.4'")
 verify=verify.replace("'source_retained':True","'source_retained':True,'game_version':'1.0.0.2850','game_sha256':'"+NEW_HASH+"','gameplay_verified':False")
 (mod/'tools/verify_update_2850.py').write_text(verify,encoding='utf8')
 (report/'applied-map.json').write_text(json.dumps({hex(k):hex(v) for k,v in mapping.items()},indent=2),encoding='utf8')
 (report/'commit-review.json').write_text(json.dumps({'hook_span_identical':True,'argument_registers_identical':True,'encoded_zero_verified':True,'full_protected_function_equivalence':False,'gameplay_verified':False},indent=2),encoding='utf8')
 print(n,'prepared candidate; gameplay pending')
if __name__=='__main__':main()
