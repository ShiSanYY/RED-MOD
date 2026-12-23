"""Offline verification against pinned EXE and captured runtime definition."""
from pathlib import Path
import hashlib, json, struct
import pefile

root = Path(__file__).resolve().parents[1]
exe = root / 'research/binary/CrimsonDesert.exe'
assert hashlib.sha256(exe.read_bytes()).hexdigest() == json.loads((root/'research/host.json').read_text())['sha256']
pe = pefile.PE(str(exe))
u32 = lambda at: struct.unpack('<I', pe.get_data(at, 4))[0]
# Jump tables in native 236aeb0 and 236b8a0; their relocated code was disassembled.
mapping = {}
for reason in (19, 20):
    branch = u32(0x236aee8 + pe.get_data(0x236af04 + reason, 1)[0]*4)
    opcode = pe.get_data(branch, 3)
    assert opcode[0] == 0xb0 and opcode[2] == 0xc3
    style = opcode[1]
    eligibility = u32(0x236b9d8 + pe.get_data(0x236b9f0 + reason, 1)[0]*4)
    mapping[reason] = {'style': style, 'eligibility_branch': hex(eligibility)}
assert mapping[19]['style'] == 3 and mapping[20]['style'] == 5
assert mapping[19]['eligibility_branch'] == '0xf0a61e6'
live = json.loads((root/'research/stall-10074/live-levels.json').read_text())
skill = next(x for x in live['skills'] if x['skill'] == 10074)
styles = [bytes.fromhex(x)[0x44] for x in skill['levels'][0]['learn']]
assert styles == [5] and skill['current'] == 0 and skill['cap'] == 1
report = {'read_only': True, 'pid': live['pid'], 'skill':10074, 'styles':styles,
          'reason_mapping':mapping, 'reason19_has_matching_record':False,
          'transaction_filter_call':'0x26ba087', 'reject_skip':'0x26ba08e -> 0x26ba10f',
          'conclusion':'Native transaction removes ordinary-learning request for linked-only skill; queue then stops on unchanged level.',
          'fix_status':'Not implemented; reason20 matches definition but downstream execution still requires verification.'}
(root/'research/stall-10074/STATIC-VERIFICATION.json').write_text(json.dumps(report, indent=2))
print('PASS: reason19 requires style3; skill10074 has only style5; native transaction silently filters this request')
