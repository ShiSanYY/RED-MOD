from pathlib import Path
import shutil,json
m=Path('mods/马上武器安放');backup=m/'build/registry-fix-only-0.1.1';backup.mkdir(exist_ok=True)
for folder in ['src','tests','tools']:
 dest=backup/folder
 if not dest.exists():shutil.copytree(m/folder,dest,ignore=shutil.ignore_patterns('__pycache__'))
# Positive LeftMeters keeps the UI unambiguous; +X in the game is right.
for rel in ['src/mount_policy.hpp','tests/policy_tests.cpp']:
 p=m/rel;s=p.read_text('utf8').replace('right','left');
 if rel.endswith('mount_policy.hpp'):s=s.replace('{s.left*horse.scale[0]','{-s.left*horse.scale[0]').replace('+X left','+X right')
 else:s=s.replace('+std::cos(a)*cfg.left','-std::cos(a)*cfg.left').replace('-std::sin(a)*cfg.left','+std::sin(a)*cfg.left')
 p.write_text(s,encoding='utf8')
p=m/'src/runtime.cpp';s=p.read_text('utf8').replace('RightMeters','LeftMeters').replace('0.1.1','0.2.0');p.write_text(s,encoding='utf8')
p=m/'MaShangWuQiAnFang.ini';s=p.read_text('utf-8-sig').replace('RightMeters','LeftMeters').replace('right','left').replace('右','左');p.write_text(s,encoding='utf-8-sig')
for rel in ['tools/build.py','tools/package.py','tools/validate_live.py','tools/replay_live.py']:
 p=m/rel;s=p.read_text('utf8').replace('0.1.1','0.2.0');p.write_text(s,encoding='utf8')

