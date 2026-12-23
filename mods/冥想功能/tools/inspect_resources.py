"""Create reproducible string-reference evidence from extracted copies only."""
from pathlib import Path
import re
import json

ROOT = Path(__file__).resolve().parents[1]


def main():
    records = []
    camera_mappings = []
    for path in sorted((ROOT / 'research/extracted').rglob('*')):
        if path.suffix not in {'.paac','.paseq','.paseqc','.pastage'}:
            continue
        hits = []
        data=path.read_bytes()
        if path.name.startswith('skill_learn_sword_camera') and path.suffix=='.paseq':
            camera_mappings.append({'camera':path.name,'animation_references':[
                {'offset':hex(m.start()),'animation':m.group().decode('ascii')}
                for m in re.finditer(rb'character/motion/[a-zA-Z0-9_/]+\.paa',data)]})
        for match in re.finditer(rb'[\x20-\x7e]{6,}', data):
            if re.search(rb'meditat|mediat|reviv|resur|skilllearn|skill_learn|invinc|immortal|damage|key_|\.paa|\.paseq|timewarp|SLEEP_|SetTimeOfDay|ApplySkill',match.group(),re.I):
                hits.append({'offset':hex(match.start()),'text':match.group().decode('ascii')})
        if hits:
            records.append({'file':str(path.relative_to(ROOT)),'strings':hits})
    (ROOT / 'research/resource_strings.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT / 'research/sword_dance_mapping.json').write_text(json.dumps(camera_mappings,indent=2),encoding='utf-8')
    print(f'{len(records)} files with relevant raw strings; prefixes may contain length bytes, not parsed field values.')


if __name__ == '__main__':
    main()
