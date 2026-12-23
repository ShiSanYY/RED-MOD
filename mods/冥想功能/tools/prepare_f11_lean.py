from pathlib import Path
import shutil
M=Path(__file__).resolve().parents[1];S=M/'src/f11-lean-1.7.6'
assert not S.exists();shutil.copytree(M/'src/f11-faces-1.7.5',S)
p=S/'meditation_equipment.hpp';t=p.read_text('utf8')
t=t.replace('const float tilt=j==0?.2094395102f:-.1745329252f;', '''const float previous_tilt=j==0?.2094395102f:-.1745329252f;
        const auto spacing_rotation=multiply(yaw,multiply({0,0,std::sin(-previous_tilt/2),std::cos(-previous_tilt/2)},upright));
        // Keep 1.7.5 anchors/spacing exactly; only reduce opposite vertical lean.
        const float tilt=j==0?.0698131701f:-.1221730476f;''')
t=t.replace('v=rotate(out[i].rotation,v);const float projected=', 'v=rotate(spacing_rotation,v);const float projected=')
p.write_text(t,encoding='utf8')
p=S/'sequence_full_trial_runtime.cpp';t=p.read_text('utf8').replace('release_1_7_5_f11_broad_faces_loaded_no_hook_yet','release_1_7_6_f11_reduced_lean_loaded_no_hook_yet');p.write_text(t,encoding='utf8')
for a,b in [('build_f11_faces.py','build_f11_lean.py'),('test_f11_faces_context.py','test_f11_lean_context.py'),('package_f11_faces.py','package_f11_lean.py')]:
 t=(M/'tools'/a).read_text('utf8').replace('1.7.5','1.7.6').replace('1.7.4','1.7.5').replace('f11-faces-1.7.6','f11-lean-1.7.6').replace('test_f11_faces_context.py','test_f11_lean_context.py')
 if a.startswith('build'):t=t.replace('tests/f11-faces/weapon_rotation_tests.cpp','tests/f11-lean/weapon_rotation_tests.cpp')
 if a.startswith('package'):t=t.replace('12/10度轻斜','4/7度反向轻斜')
 (M/'tools'/b).write_text(t,encoding='utf8')
D=M/'tests/f11-lean';D.mkdir(exist_ok=True)
t=(M/'tests/f11-faces/weapon_rotation_tests.cpp').read_text('utf8')
t=t.replace('#include <cassert>', '#define meditation previous_meditation\n#include "../../src/f11-faces-1.7.5/meditation_equipment.hpp"\n#undef meditation\n#include <cassert>')
t=t.replace('for(float h:', '''previous_meditation::equipment::Snapshot prior{};
 for(unsigned i:{0u,2u}){prior.models[i].record=s.models[i].record;prior.models[i].bounds=s.models[i].bounds;}
 for(float h:''')
t=t.replace('std::array<std::array<float,3>,2> anchor{};', '''std::array<previous_meditation::equipment::Transform,5> old{};
  assert(previous_meditation::equipment::layout(prior,{1500,20,-1500},h,old));
  std::array<std::array<float,3>,2> anchor{};''')
t=t.replace('assert(blade[1]>.97f&&blade[1]<.99f);', '''assert(std::abs(blade[1]-std::cos(j==0?.0698131701f:.1221730476f))<.00001f);
   const auto old_normal=previous_meditation::equipment::rotate(old[i].rotation,{0,1,0});
   for(unsigned a=0;a<3;++a)assert(std::abs(old_normal[a]-n[a])<.00001f);
   auto old_anchor=previous_meditation::equipment::rotate(old[i].rotation,{(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+(b[5]-b[2])*.2f});
   for(unsigned a=0;a<3;++a){old_anchor[a]+=old[i].position[a]+(a==1?0:1000.f*old[i].tile[a==0?0:1]);
       assert(std::abs(old_anchor[a]-anchor[j][a])<.001f);}
   const auto edge=eq::rotate(t[i].rotation,{1,0,0});
   assert((blade[0]*edge[0]+blade[2]*edge[2])*(j==0?1.f:-1.f)>0);''')
t=t.replace('lean and planting','4/7deg opposite lean, identical 1.7.5 anchors and broad-face normals')
(D/'weapon_rotation_tests.cpp').write_text(t,encoding='utf8')
