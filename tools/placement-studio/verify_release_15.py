from pathlib import Path
import json,sys,subprocess,os
R=Path('E:/RED MOD');M=R/'mods/冥想功能';O=M/'research/placement-1.7.15'
(O/'COMPATIBILITY.json').write_text(json.dumps({'changed_files':['meditation_equipment.hpp'],'hooks_unchanged':True,'game_build':'2850','gameplay_verified':False},indent=2),encoding='utf8')
sys.path.insert(0,str(R/'tools/placement-studio'))
s= (R/'tools/placement-studio/check_selected_meshes.py').read_text('utf8').replace('placement-1.7.14','placement-1.7.15')
exec(compile(s,str(R/'tools/placement-studio/check_selected_meshes.py'),'exec'),{'__file__':str(R/'tools/placement-studio/check_selected_meshes.py')})
from prepare_scenes import matrix,np
from verify_saved import axis,translation
sys.path.insert(0,str(R/'tools/patch-coordination'));from build_updates import run,ZIG
exe=O/'reference.exe';run([ZIG,'c++','-std=c++23','-O2','-I',M/'src/placement-1.7.15',M/'research/placement-studio/reference.cpp','-o',exe],O,'reference-build')
result=subprocess.check_output([str(exe)],text=True);poses=[matrix(list(map(float,line.split()))) for line in result.splitlines()]
scene=json.loads((O/'scene.json').read_text('utf8'));saved=json.loads((O/'selection.json').read_text('utf8'))
errors={}
for i,role in enumerate(['primary','secondary']):
 actual=poses[i];expected=np.array(saved['matrices'][role]).reshape(4,4).T
 errors[role]={'translation_m':float(np.linalg.norm(actual[:3,3]-expected[:3,3])),'rotation_max':float(np.max(np.abs(actual[:3,:3]-expected[:3,:3])))}
print(errors)
(O/'SAVED-MATRIX-COMPARISON.json').write_text(json.dumps(errors,indent=2),encoding='utf8')
