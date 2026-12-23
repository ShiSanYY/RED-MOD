from pathlib import Path
import shutil
M=Path(__file__).resolve().parents[1];S=M/'src/f11-direction-1.7.3'
assert not S.exists();shutil.copytree(M/'src/f11-layout-1.7.2',S)
p=S/'meditation_equipment.hpp';t=p.read_text('utf8')
t=t.replace('// Reference arrows: separate headings for short and long crossguards.',
 '// Reference arrows specify projected blade axes, not crossguards. Opposite\n    // lean signs need opposite quarter-turns so both projected hilts point alike.')
old='const float weapon_facing=facing+(i==0?0.f:.1745329252f);'
assert old in t;t=t.replace(old,'const float weapon_facing=facing+(i==0?1.5707963268f:-1.5707963268f+.1745329252f);')
p.write_text(t,encoding='utf8')
p=S/'sequence_full_trial_runtime.cpp';t=p.read_text('utf8').replace('release_1_7_2_f11_layout_loaded_no_hook_yet','release_1_7_3_f11_blade_direction_loaded_no_hook_yet');p.write_text(t,encoding='utf8')
for a,b in [('build_f11_layout.py','build_f11_direction.py'),('test_f11_layout_context.py','test_f11_direction_context.py'),('package_f11_layout.py','package_f11_direction.py')]:
 t=(M/'tools'/a).read_text('utf8').replace('1.7.2','1.7.3').replace('1.7.1','1.7.2').replace('f11-layout-1.7.3','f11-direction-1.7.3')
 t=t.replace('test_f11_layout_context.py','test_f11_direction_context.py')
 if a.startswith('build'):t=t.replace('tests/f11-layout/weapon_rotation_tests.cpp','tests/f11-direction/weapon_rotation_tests.cpp')
 if a.startswith('package'):
  start=t.index(' spec[5]=');end=t.index(' spec[6]=',start)
  t=t[:start]+" spec[5]+=' 1.7.3修正F11双剑俯视长轴：按箭头同向偏斜，避免与肩膀线平行，保留当前锚点间距、轻微倾斜和插地深度。'\n"+t[end:]
 (M/'tools'/b).write_text(t,encoding='utf8')
D=M/'tests/f11-direction';D.mkdir(exist_ok=True)
t=(M/'tests/f11-layout/weapon_rotation_tests.cpp').read_text('utf8')
a=t.index('   const auto guard=');b=t.index('\n  }',a)
t=t[:a]+'''   // Check the blade/hilt long-axis projection itself, not the guard.
   const float planar=std::hypot(axis[0],axis[2]);assert(planar>.17f&&planar<.21f);
   const float expected=facing+(i==0?0.f:.1745329252f);
   assert(std::abs(axis[0]/planar+std::sin(expected))<.00001f);
   assert(std::abs(axis[2]/planar+std::cos(expected))<.00001f);
   // Mostly fore/aft, NOT along shoulder line; both hilts follow arrow direction.
   assert(axis[0]*std::sin(facing)+axis[2]*std::cos(facing)<-.16f);
   assert(std::abs(axis[0]*std::cos(facing)-axis[2]*std::sin(facing))<.04f);
'''+t[b:]
t=t.replace('independent headings, closer spacing','projected blade directions match arrow axes, preserved spacing')
(D/'weapon_rotation_tests.cpp').write_text(t,encoding='utf8')
