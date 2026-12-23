from pathlib import Path
M=Path(__file__).resolve().parents[1];S=M/'src/f11-layout-1.7.2'
def edit(n,a,b):
 p=S/n;t=p.read_text('utf8');assert a in t;(p).write_text(t.replace(a,b),encoding='utf8')
edit('campfire_player_context.hpp','forward_distance=.85f','forward_distance=1.0f')
edit('meditation_equipment.hpp','''    // Clockwise seen from above: -45 degrees about world +Y.
    // Position offsets retain the original facing; rotate each planted weapon in place.
    const float weapon_facing=facing-.7853981633974483f;
    const std::array<float,4> yaw={0,std::sin(weapon_facing/2),0,std::cos(weapon_facing/2)};
''','''    // Reference arrows: separate headings for short and long crossguards.
''')
edit('meditation_equipment.hpp','+.004f;','+.04f;')
edit('meditation_equipment.hpp','''        const float tilt=i==0?.2094395102f:-.1745329252f;''','''        const float weapon_facing=facing+(i==0?0.f:.1745329252f);
        const std::array<float,4> yaw={0,std::sin(weapon_facing/2),0,std::cos(weapon_facing/2)};
        const float tilt=i==0?.2094395102f:-.1745329252f;''')
edit('meditation_equipment.hpp','i==0?.46f:.72f','i==0?.52f:.68f')
edit('sequence_full_trial_runtime.cpp','release_1_7_1_f10_right_hilt_loaded_no_hook_yet','release_1_7_2_f11_layout_loaded_no_hook_yet')
for a,b in [('build_f10_right.py','build_f11_layout.py'),('test_f10_right_context.py','test_f11_layout_context.py')]:
 t=(M/'tools'/a).read_text('utf8').replace('f10-right-1.7.1','f11-layout-1.7.2').replace("'version':'1.7.1'","'version':'1.7.2'").replace('test_f10_right_context.py','test_f11_layout_context.py')
 if a.startswith('build'):
  t=t.replace("MOD/'tests/release-1.3.5/weapon_rotation_tests.cpp'","MOD/'tests/f11-layout/weapon_rotation_tests.cpp'").replace("p=MOD/'tests/f10-right'/p.name","p=MOD/'tests/f11-layout'/p.name")
 (M/'tools'/b).write_text(t,encoding='utf8')
D=M/'tests/f11-layout';D.mkdir(exist_ok=True)
t=(M/'tests/f10-right/campfire_player_context_tests.cpp').read_text('utf-8-sig').replace('993.85f','994.0f').replace('2002.15f','2002.0f')
(D/'campfire_player_context_tests.cpp').write_text(t,encoding='utf8')
