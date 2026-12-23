from pathlib import Path
import shutil,json,sys
R=Path(__file__).resolve().parents[2];M=R/'mods/冥想功能'
sys.path.insert(0,str(R/'tools/maintenance'));import offline_conflict_audit as audit
audit.OUT=M/'research/placement-1.7.15/before';audit.main()
for n in ['HOOK-MANIFEST.json','PRIOR-LOG-EVIDENCE.json']:shutil.copyfile(M/'research/placement-1.7.14'/n,M/'research/placement-1.7.15'/n)
S=M/'src/placement-1.7.15';shutil.copytree(M/'src/placement-1.7.14',S)
p=S/'meditation_equipment.hpp';t=p.read_text('utf8').replace('1.7.14:','1.7.15:')
start=t.index('    const auto local_turn=');end=t.index('        const auto after=',start)
t=t[:start]+'''    for(unsigned j=0;j<2;++j){
        const float y=(j==0?25.5f:19.f)*degree;
        const auto xz=j==0?std::array<float,4>{0,0,0,1}:
            multiply({std::sin(4.3f*degree/2),0,0,std::cos(4.3f*degree/2)},
                     {0,0,std::sin(3.6f*degree/2),std::cos(3.6f*degree/2)});
        const auto local_turn=multiply({0,std::sin(y/2),0,std::cos(y/2)},xz);
        auto& t=targets[j*2];const auto before=rotate(t.rotation,local_anchor[j]);
        t.rotation=multiply(multiply(actor,multiply(local_turn,inverse_actor)),t.rotation);
'''+t[end:]
t=t.replace('{.033f,0,-.062f}','{-.025f,0,-.069f}');p.write_text(t,encoding='utf8')
p=S/'release_runtime.cpp';p.write_text(p.read_text('utf8').replace('1.7.14','1.7.15'),encoding='utf8')
for a,b in [('build_placement_14.py','build_placement_15.py'),('test_placement_14_context.py','test_placement_15_context.py')]:
 t=(M/'tools'/a).read_text('utf8').replace('1.7.14','1.7.15').replace('placement-14','placement-15').replace('test_placement_14','test_placement_15');(M/'tools'/b).write_text(t,encoding='utf8')
T=M/'tests/placement-15';T.mkdir();t=(M/'tests/placement-14/weapon_rotation_tests.cpp').read_text('utf8')
t=t.replace('{.033f,0,-.062f}','{-.025f,0,-.069f}').replace('if(j==1)relative=yaw(turn(yaw(relative,-h)),h);','relative=yaw(relative,-h);\n    if(j==1)relative=turn(relative);\n    relative=yaw(yaw(relative,(j==0?25.5f:19.f)*3.14159265359f/180),h);').replace('independent X/Z rotation','independent YXZ rotation')
(T/'weapon_rotation_tests.cpp').write_text(t,encoding='utf8')
changes=[p.name for p in S.iterdir() if p.is_file() and p.read_bytes()!=(M/'src/placement-1.7.14'/p.name).read_bytes()]
assert sorted(changes)==['meditation_equipment.hpp']
(M/'research/placement-1.7.15/COMPATIBILITY.json').write_text(json.dumps({'changed_files':changes,'hooks_unchanged':True,'game_build':'2850','gameplay_verified':False},indent=2),encoding='utf8')
print('Prepared 1.7.15; absolute deltas still use 1.7.13 baseline')
