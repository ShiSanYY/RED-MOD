"""Independent native layout and accepted horse-reference checks."""
from audit_2944 import *
import zipfile
def main():
 p=pefile.PE(str(NEW),fast_load=True);md=Cs(CS_ARCH_X86,CS_MODE_64)
 med=ROOT/'mods/冥想功能';horse=ROOT/'mods/马上武器安放';s=(med/'src/game-2944/meditation_equipment.hpp').read_text('utf8')
 ins=list(md.disasm(p.get_data(0x2c7beec,0x49),0x2c7beec))
 assert any(i.mnemonic=='mov' and i.op_str=='rdx, qword ptr [rax + 0x1b8]' for i in ins)
 assert s.count('model.render+0x1b8,model.render_state')==2 and 'model.render+0x1c0,model.render_state' not in s
 assert p.get_data(0x28fb845,18).hex()=='488b4168488b88a00100004881c1f0040000'
 ctor=list(md.disasm(p.get_data(0x10c7bded,0x57),0x10c7bded))
 assert any(i.op_str=='rdx, [rbx + 0x4f0]' for i in ctor)
 assert any(i.op_str=='qword ptr [rdx + 0x10], r8' for i in ctor)
 assert any(i.op_str=='qword ptr [rdx + 0x50], r8' for i in ctor)
 field=(med/'src/game-2944/campfire_player_context.hpp').read_text('utf8');assert field.count('tf+0x500')==2 and 'tf+0x540' in field
 assert p.get_data(0x3dc907f,4).hex()=='49897f60'
 assert p.get_data(0x3b3e1aa,10).hex()=='488d05ef241e02488907'
 for n in ['meditation_environment_speed.hpp','meditation_weather.hpp']:
  h=(med/'src/game-2944'/n).read_text('utf8');assert 'engine+0x60' in h and 'engine+0x68' not in h
 capture=horse/'research/distance-angle/LIVE-27560.json';d=json.loads(capture.read_text('utf8'))
 ref=next(v['reference'] for v in d['symbols'] if v['name'].endswith('::bone_follower'))
 source=(horse/'src/game-2944/bone_follow.hpp').read_text('utf8')
 values={}
 for key,expected in [('position',ref[7:10]),('rotation',ref[3:7])]:
  actual=[float(x.strip().removesuffix('f')) for x in re.search(r'reference\.'+key+r'=\{([^}]+)\}',source)[1].split(',')]
  assert struct.pack('<'+'f'*len(actual),*actual)==struct.pack('<'+'f'*len(expected),*expected);values[key]=actual
 old_ini=(horse/'build/0.2.15/payload/MaShangWuQiAnFang.ini').read_bytes()
 with zipfile.ZipFile(next((horse/'dist').glob('*.zip'))) as z:assert z.read('MaShangWuQiAnFang.ini')==old_ini
 selection=horse/'research/release-0.2.15/selection.json';sel=json.loads(selection.read_text('utf8'))
 sampled=horse/'research/placement-studio/20260916T113024Z-mounted.json';assert sha(sampled.read_bytes())==sel['capture_sha256']
 report={'game_sha256':sha(NEW.read_bytes()),'render_state_offset':'0x1b8','server_field':'0x500','server_sector':'0x540','accepted_horse_reference':values,'reference_evidence_sha256':sha(capture.read_bytes()),'selection_sha256':sha(selection.read_bytes()),'original_ini_sha256':sha(old_ini),'native_layout_checks':True,'gameplay_verified':False,'environment_root_cause':'engine environment moved from +0x68 to +0x60; native constructor stores exact environment vtable object; old field is a different class','npc_speed_scope':'This static audit does not determine the NPC root cause or certify gameplay; user confirmed acceleration on 1.7.19, see the update retrospective.'}
 save(OUT/'feedback-2/OFFLINE-CHECKS.json',report)
 print('PASS native render/field constructor layout; exact final horse reference, saved selection capture hash and six unchanged INI settings.')
if __name__=='__main__':main()
