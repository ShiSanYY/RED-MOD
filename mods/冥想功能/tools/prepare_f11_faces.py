from pathlib import Path
import shutil
M=Path(__file__).resolve().parents[1];S=M/'src/f11-faces-1.7.5'
assert not S.exists();shutil.copytree(M/'src/f11-blue-1.7.4',S)
p=S/'meditation_equipment.hpp';t=p.read_text('utf8');start=t.index('// Initial flat-ground composition;')
t=t[:start]+'''// Keep the 1.7.4 group anchor; turn the blade's broad-face normal toward
// the player. Fit a separating plane between complete transformed mesh bounds.
inline bool layout(const Snapshot& s,std::array<float,3> feet,float heading,std::array<Transform,5>& out){
    for(float f:feet)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    if(!std::isfinite(heading)||!s.models[0].record||!s.models[2].record)return false;
    const float facing=heading+3.14159265358979323846f,sn=std::sin(facing),cs=std::cos(facing);
    const std::array<float,3> center={cs*.72f+sn*.64f,0,-sn*.72f+cs*.64f};
    const float old_depth=(s.models[0].bounds[4]-s.models[0].bounds[1]
        +s.models[2].bounds[4]-s.models[2].bounds[1])/2+.04f;
    const float old_gap=std::hypot(.16f,old_depth);
    if(!std::isfinite(old_gap)||old_gap<.01f)return false;
    const std::array<float,3> axis={(cs*.16f+sn*old_depth)/old_gap,0,(-sn*.16f+cs*old_depth)/old_gap};
    const std::array<float,4> upright={-.70710678f,0,0,.70710678f};
    std::array<std::array<float,3>,2> anchors{};
    std::array<float,2> lo{},hi{};
    for(unsigned j=0;j<2;++j){const unsigned i=j*2;const auto& b=s.models[i].bounds;
        for(unsigned a=0;a<3;++a)if(!std::isfinite(b[a])||!std::isfinite(b[a+3])||b[a]>b[a+3]||b[a+3]-b[a]>10.f)return false;
        const float length=b[5]-b[2];if(length<.05f)return false;
        // Local Y is the broad-face normal; upright maps it to -Z.
        const float yaw_angle=std::atan2(center[0],center[2])+(j==0?-.0698131701f:.1221730476f);
        const std::array<float,4> yaw={0,std::sin(yaw_angle/2),0,std::cos(yaw_angle/2)};
        const float tilt=j==0?.2094395102f:-.1745329252f;
        out[i].rotation=multiply(yaw,multiply({0,0,std::sin(-tilt/2),std::cos(-tilt/2)},upright));
        const std::array<float,3> anchor={(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+length*.2f};
        anchors[j]=rotate(out[i].rotation,anchor);lo[j]=1e9f;hi[j]=-1e9f;
        for(unsigned corner=0;corner<8;++corner){std::array<float,3> v{};
            for(unsigned a=0;a<3;++a)v[a]=b[a+(((corner>>a)&1)*3)]-anchor[a];
            v=rotate(out[i].rotation,v);const float projected=v[0]*axis[0]+v[2]*axis[2];
            lo[j]=std::fmin(lo[j],projected);hi[j]=std::fmax(hi[j],projected);}
    }
    // Minimum separation along the original pair axis, with a real 1cm gap.
    // Safety takes precedence over making oversized custom equipment closer.
    const float gap=std::fmax(.06f,hi[0]-lo[1]+.01f);
    if(!std::isfinite(gap)||gap>2.f)return false;
    for(unsigned j=0;j<2;++j){auto& t=out[j*2];const float offset=(j==0?-.5f:.5f)*gap;
        t.position={feet[0]+center[0]+axis[0]*offset-anchors[j][0],feet[1]-anchors[j][1],
                    feet[2]+center[2]+axis[2]*offset-anchors[j][2]};
        for(unsigned a:{0u,2u}){const float cell=std::floor((t.position[a]+500.f)/1000.f);
            t.tile[a==0?0:1]=std::int16_t(cell);t.position[a]-=cell*1000.f;}
        if(!finite(t))return false;
    }
    return true;
}
}
''';p.write_text(t,encoding='utf8')
p=S/'sequence_full_trial_runtime.cpp';t=p.read_text('utf8').replace('release_1_7_4_f11_blue_arrows_loaded_no_hook_yet','release_1_7_5_f11_broad_faces_loaded_no_hook_yet');p.write_text(t,encoding='utf8')
for a,b in [('build_f11_blue.py','build_f11_faces.py'),('test_f11_blue_context.py','test_f11_faces_context.py'),('package_f11_blue.py','package_f11_faces.py')]:
 t=(M/'tools'/a).read_text('utf8').replace('1.7.4','1.7.5').replace('1.7.3','1.7.4').replace('f11-blue-1.7.5','f11-faces-1.7.5').replace('test_f11_blue_context.py','test_f11_faces_context.py')
 if a.startswith('build'):t=t.replace('tests/f11-blue/weapon_rotation_tests.cpp','tests/f11-faces/weapon_rotation_tests.cpp')
 if a.startswith('package'):
  a1=t.index(' spec[5]+=');b1=t.index(' spec[6]=',a1)
  t=t[:a1]+" spec[5]+=' 1.7.5以文字需求为准：F11两剑宽面朝主角，分别偏转-4度/+7度，保留整体中心、轻斜及插地深度；按模型完整包围盒靠近并留1厘米分隔，超大模型优先避免重叠。F11首次5段齐全后抽选保持。'\n"+t[b1:]
 (M/'tools'/b).write_text(t,encoding='utf8')
