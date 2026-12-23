from pathlib import Path
import struct,json,hashlib,pefile
M=Path(__file__).resolve().parents[1];O=M/'research/fade-failure-0.2.8'
game=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
with game.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
p=pefile.PE(str(game),fast_load=True)
assert struct.unpack('<I',p.get_data(0x1298120+8*4,4))[0]==0x1297d02
assert struct.unpack('<I',p.get_data(0x1298120+30*4,4))[0]==0x12980fc
for end,disp,value in [(0x1297d0a,0x49bef72,.5),(0x1297d19,0x49bf3fb,4.),
 (0x1297d35,0x49bf2cf,2.),(0x1297d3d,0x49bf0bb,1.),(0x1297d4d,0x49bf0ab,1.)]:
 assert struct.unpack('<f',p.get_data(end+disp,4))[0]==value
def ease(t):return 4*t*t*t if t<.5 else (2*t-2)*(2*t-2)*(t-1)+1
weights=[ease(i/10000) for i in range(10001)]
assert weights[0]==0 and weights[-1]==1 and all(a<=b for a,b in zip(weights,weights[1:]))
assert weights[1]/.0001<1e-5 and (1-weights[-2])/.0001<1e-5
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
preserved={}
for name in ('mount_policy.hpp','mount_memory.hpp','bone_follow.hpp','phase_trace.hpp'):
 assert sha(M/'src'/name)==sha(M/'build/0.2.7/source/src'/name);preserved[name]=sha(M/'src'/name)
assert sha(M/'MaShangWuQiAnFang.ini')==sha(M/'build/0.2.7/source/MaShangWuQiAnFang.ini')
for f in (M/'build/0.2.8/Resources/files').rglob('*'):
 if f.is_file():assert sha(f)==sha(M/'build/0.2.6/Resources/files'/f.relative_to(M/'build/0.2.8/Resources/files'))
(O/'NATIVE-CHECKS.json').write_text(json.dumps({'passed':True,'native_curve':8,'previous_curve':30,
 'samples':len(weights),'monotone':True,'zero_endpoint_slope':True,'preserved_sources':preserved,
 'position_ini_unchanged':True,'four_resources_unchanged':True,'gameplay_verified':False},indent=2),encoding='utf8')
print('PASS native easing table/constants/endpoint slopes; placement, reader, bone, phase, INI and four resources preserved')
