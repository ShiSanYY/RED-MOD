from prepare_scenes import *
import subprocess,os
out=ROOT/'mods/冥想功能/research/placement-studio';out.mkdir(exist_ok=True)
snap=json.loads((ROOT/'mods/冥想功能/preview-calibrated/assets/capture.json').read_text('utf8'))
rows=[next(a for a in snap['equipment']['attachments'] if a['name']==n) for n in ('CD_MainWeapon_Sword_R','CD_TwoHandWeapon_Sword')]
source='#include "meditation_equipment.hpp"\n#include <cstdio>\nint main(){using namespace meditation::equipment;Snapshot s;std::array<Transform,5> result;\n'
for i,row in enumerate(rows):source+=f's.models[{i*2}].record=1;s.models[{i*2}].bounds={{'+','.join(format(v,'.9e')+'f' for v in row['scene']['bounds'])+'};\n'
source+='if(!layout(s,{0,0,0},0,result))return 2;for(unsigned i:{0u,2u}){auto t=result[i];for(float x:t.scale)printf("%.9g ",x);for(float x:t.rotation)printf("%.9g ",x);for(float x:t.position)printf("%.9g ",x);printf("%d %d\\n",t.tile[0],t.tile[1]);}}\n'
(out/'reference.cpp').write_text(source)
env=os.environ.copy();env['ZIG_GLOBAL_CACHE_DIR']=str(out/'zig-global');env['ZIG_LOCAL_CACHE_DIR']=str(out/'zig-local')
zig=ROOT/'mods/冥想功能/.venv/Lib/site-packages/ziglang/zig.exe';exe=out/'reference.exe'
subprocess.run([str(zig),'c++','-std=c++23','-O2','-I',str(ROOT/'mods/冥想功能/src/f11-spacing-1.7.13'),str(out/'reference.cpp'),'-o',str(exe)],env=env,check=True)
result=subprocess.check_output([str(exe)],text=True);expected=[matrix(list(map(float,line.split()))) for line in result.splitlines()]
scene=json.loads((ROOT/'mods/冥想功能/preview-calibrated/scene.json').read_text('utf8'))
poses=[np.array(next(m for m in scene['models'] if m['role']==role)['matrix']).reshape(4,4).T for role in ('primary','secondary')]
a=np.linalg.inv(expected[1])@expected[0];b=np.linalg.inv(poses[1])@poses[0]
report={'relativePositionErrorMeters':float(np.linalg.norm(a[:3,3]-b[:3,3])),'relativeRotationMatrixMaxError':float(np.max(np.abs(a[:3,:3]-b[:3,:3]))),
 'runtimeSource':'src/f11-spacing-1.7.13/meditation_equipment.hpp','actualModels':[r['model_component']['model'] for r in rows],
 'expectedRelative':a.tolist(),'observedRelative':b.tolist(),'read_only':True}
print(json.dumps(report,indent=2));(out/'GEOMETRY-VERIFIED.json').write_text(json.dumps(report,indent=2),encoding='utf8')
assert report['relativePositionErrorMeters']<.001 and report['relativeRotationMatrixMaxError']<.0001
