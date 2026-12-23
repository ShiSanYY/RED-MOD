"""Read local revival resources; string evidence is not a decoded timeline."""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'research/extracted/0014/sequencer/binary__/stageseq/contents/revivepoint'
report={'scope':'String references with byte offsets; no inferred timeline order', 'files':[]}
for path in sorted(folder.glob('*')):
    data=path.read_bytes();strings=[]
    for m in re.finditer(rb'[\x20-\x7e]{4,}',data):
        start=m.start();text=m.group().decode('ascii')
        prefix=struct.unpack_from('<I',data,start-4)[0] if start>=4 else None
        valid=prefix in (len(m.group()),len(m.group())+1)
        strings.append({'offset':hex(start),'text':text,'u32_length_prefix_matches':valid})
    report['files'].append({'file':str(path.relative_to(ROOT)),
        'sha256':hashlib.sha256(data).hexdigest(),'strings':strings})
(ROOT/'research/revival_sequence_strings.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
for item in report['files']:
    print('\n'+item['file'])
    for row in item['strings']:
        if re.search(r'REVIVE|MEDIATION|ApplySkill|BodyAnimation|\.paa$|CheckActionAttribute|condition_actionAttribute', row['text']):
            print(row['offset'],row['text'])

skill_folder=ROOT/'research/extracted/0008/gamedata/binarystaticinfo__/bin'
skill_report=[]
for path in sorted(skill_folder.glob('skill.staticinfo*')):
    data=path.read_bytes()
    hits=[{'offset':hex(m.start()),'text':m.group().decode('ascii')}
          for m in re.finditer(rb'[\x20-\x7e]{4,}',data)
          if re.search(rb'medit|mediat|revive',m.group(),re.I)]
    skill_report.append({'file':str(path.relative_to(ROOT)),
        'sha256':hashlib.sha256(data).hexdigest(),
        'exact_revive_token_present':b'SIT_MEDIATION_REVIVE' in data,'hits':hits})
(ROOT/'research/revival_skill_string_checks.json').write_text(json.dumps(skill_report,indent=2),encoding='utf-8')
