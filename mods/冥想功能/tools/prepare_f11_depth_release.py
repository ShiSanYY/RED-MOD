"""Freeze 1.7.10 evidence and prepare its one-shot packaging entry."""
from pathlib import Path
import json,hashlib,ast,os
M=Path(__file__).resolve().parents[1];O=M/'research/f11-depth-1.7.10'
assert not (M/'build/f11-depth-1.7.10/SEALED.json').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=M/'src/f11-preview-1.7.9';new=M/'src/f11-depth-1.7.10'
changed=[p.name for p in new.iterdir() if sha(p)!=sha(old/p.name)]
assert changed==['meditation_equipment.hpp']
a=(old/changed[0]).read_text('utf8');b=(new/changed[0]).read_text('utf8')
addition='''        // 1.7.10: main one-handed sword belongs on the actor-facing side.
        // Reverse only relative depth; preserve screen X, ground Y and rotations.
        delta[2]=-delta[2];
'''
assert b.replace(addition,'').replace('rotate(targets[2].rotation,{0,-1,0});const auto depth=rotate(frame,{0,0,-1})','rotate(targets[2].rotation,{0,1,0});const auto depth=rotate(frame,{0,0,1})')==a
live=json.loads((O/'before/LIVE-AUDIT.json').read_text('utf8'))
assert sum(x['current_project_release'] for x in live['loaded_asi'])==9
log=Path(os.environ['LOCALAPPDATA'])/'CrimsonMeditation/CrimsonMeditation.jsonl'
events=[]
for line in log.read_text('utf8',errors='replace').splitlines():
 try:row=json.loads(line)
 except json.JSONDecodeError:continue
 if row.get('pid')==live['pid'] and any(k in row.get('event','') for k in ['init','equipment']):events.append(row)
record={'runtime_source_changes':changed,'all_hook_installation_and_callback_sources_identical_to_1_7_9':True,
 'pid':live['pid'],'live_report':'before/LIVE-AUDIT.json','game_build':'1.0.0.2850','latest_equipment_events':events[-12:],
 'cause':'1.7.9 interprets selected preview main negative Z as farther from actor and moves it further away for clearance; user requires one-hand sword nearest actor.',
 'change':'Only mirror relative depth around secondary ground anchor and reverse clearance plane/direction; no rotation, X, Y or weapon role changes.',
 'gameplay_verified':False,'third_party_limit':'CrimsonRoute complete hook manifest unknown; retired YuanSuMianYi still loaded, known entry disjoint.'}
(O/'COMPATIBILITY.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
manifest=json.loads((M/'research/f11-preview-1.7.9/HOOK-MANIFEST.json').read_text('utf8'))
manifest['baseline']='Source-identical hook plumbing to 1.7.9; source hashes checked; 1.7.10 changes only depth geometry.'
for row in manifest['code_sites']:
 if row['mod']=='冥想功能':row['package']='mods/冥想功能/dist/冥想-1.7.10-2850-DMM.zip'
(O/'HOOK-MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
text=(M/'tools/package_f11_preview.py').read_text('utf8')
text=text.replace('1.7.9','NEXT_VERSION').replace('1.7.8','1.7.9').replace('NEXT_VERSION','1.7.10')
text=text.replace('f11-preview-1.7.10','f11-depth-1.7.10').replace('all_hook_installation_and_callback_sources_identical_to_1_7_8','all_hook_installation_and_callback_sources_identical_to_1_7_9')
old_effect=next(ast.literal_eval(line.strip()[4:]) for line in (M/'tools/package_f11_preview.py').read_text('utf8').splitlines() if line.startswith(' new='))
new_effect=old_effect.replace('必要时仅将主武器向后错开；项目已有两剑边界约额外2.8厘米，不改变正面投影。','主武器（单手剑）排在靠近主角的一侧，副武器排在远侧；必要时主武器继续朝主角方向避让，保留正面投影。')
lines=text.splitlines(keepends=True)
for i,line in enumerate(lines):
 if line.startswith(' old='):lines[i]=' old='+repr(old_effect)+'\n'
 if line.startswith(' new='):lines[i]=' new='+repr(new_effect)+'\n'
 if line.startswith(' spec[6]='):lines[i]=" spec[6]='1.7.10仅修正F11前后排位：主武器单手剑靠近主角，副武器在远侧；保留1.7.9的旋转、正面位置、插入比例和副剑锚点。39组本地检查及火枪双加载顺序通过，游戏内外观及组合待验收。钩子、F10/F12、篝火与按键不改。'\n"
(M/'tools/package_f11_depth.py').write_text(''.join(lines),encoding='utf8')
print('Depth-only source diff verified; read-only live evidence recorded; package entry prepared')
