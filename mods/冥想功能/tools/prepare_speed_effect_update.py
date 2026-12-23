"""Create an unshipped development copy; never modify a sealed baseline."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
src = root / 'src/speed-effects-2850'
if src.exists():
    raise RuntimeError('Development tree already exists; refusing to overwrite')
shutil.copytree(root / 'src/release-1.3.5', src)
replacements = {
    'release_runtime.cpp': [('// 1.3.5:', '// Development, not delivered:'),
                            ('MEDITATION_NPC_FACTOR 8', 'MEDITATION_NPC_FACTOR 15'),
                            ('factor==8.f', 'factor==15.f'), ('factor==4.f', 'factor==8.f')],
    'meditation_npc_speed.hpp': [('production explicitly selects 8x', 'this development build explicitly selects 15x'),
                               ('factor==4.f||factor==8.f', 'factor==4.f||factor==8.f||factor==15.f')],
    'meditation_environment_speed.hpp': [('factor=4.f', 'factor=8.f')],
    'sequence_environment_speed.inl': [('\\"factor\\":4', '\\"factor\\":8')],
}
for name, pairs in replacements.items():
    path = src / name
    text = path.read_text(encoding='utf8')
    for old, new in pairs:
        if old not in text:
            raise RuntimeError(f'Missing expected baseline text: {name}: {old}')
        text = text.replace(old, new)
    path.write_text(text, encoding='utf8')
print('Prepared development source; shared-clock campfire guard remains until isolation is verified.')
