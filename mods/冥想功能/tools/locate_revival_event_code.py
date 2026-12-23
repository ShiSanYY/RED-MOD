"""Find bounded static string references for revival event types."""
import bisect
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();modes=parser.add_mutually_exclusive_group();modes.add_argument('--body-animation',action='store_true');modes.add_argument('--skill-tree',action='store_true');modes.add_argument('--camera',action='store_true');modes.add_argument('--equipment',action='store_true');modes.add_argument('--control-input',action='store_true');parser.add_argument('--word',action='append');parser.add_argument('--prefix');args=parser.parse_args()
data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected=json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))['sha256']
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Local EXE changed')
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3])
base=pe.OPTIONAL_HEADER.ImageBase
wanted=['GameData_TimelineEvent_ApplySkill','SequencerCustomApplySkillEvent_ITimelineEventData','SIT_MEDIATION_REVIVE']
if args.body_animation:wanted=['GameData_TimelineEvent_BodyAnimation','GameBodyAnimationEventData','SequencerCustomBodyAnimationEvent_ITimelineEventData']
prefix='body_animation_event' if args.body_animation else 'revival_event'
if args.camera:
    wanted=['CameraSelectorEventData','CameraComponent','CameraFollowProcessor','SegmentFinished']
    prefix='camera_event'
if args.skill_tree:
    wanted=['UIGamePlayControlRootSkillTree','SkillTreeMedia','skill_learn_sword_camera','skill_learn_sword_camera.paseq']
    prefix='skill_tree'
if args.equipment:
    wanted=['SequencerEquipmentInOut_ITimelineEventData','GameAttachEventData',
            'SequencerEquipmentInOut', 'EquipmentInOutEventData']
    prefix='equipment_event'
if args.control_input:
    wanted=['GameData_TimelineEvent_Control_Input', 'SequencerControl_Input_ITimelineEventData', '_endInputAction']
    prefix='revival_input_event_91'
if args.word:
    if not args.prefix or not re.fullmatch('[a-z0-9_]{1,48}',args.prefix) or len(args.word)>8:raise ValueError('Invalid custom search')
    wanted=args.word;prefix=args.prefix
targets={}
for word in wanted:
    for match in re.finditer(re.escape(word.encode()+b'\0'),data):
        targets[pe.get_rva_from_offset(match.start())]=word
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[a for a,b in bounds]
engine=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
pattern=re.compile(rb'[\x48-\x4f][\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]....',re.S)
refs=[];listing=[];decoded={}
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    for match in pattern.finditer(section.get_data()):
        rva=section.VirtualAddress+match.start()
        target=rva+7+struct.unpack_from('<i',match.group(),3)[0]
        if target not in targets:continue
        index=bisect.bisect_right(starts,rva)-1
        bound=bounds[index] if index>=0 and rva<bounds[index][1] else None
        verified=False
        if bound and bound[1]-bound[0]<=32768:
            if bound[0] not in decoded:
                ins=list(engine.disasm(pe.get_data(bound[0],bound[1]-bound[0]),base+bound[0]))
                decoded[bound[0]]={i.address-base for i in ins}
                listing.append('\nFUNCTION '+hex(bound[0]))
                listing.extend(f'{i.address-base:08x} {i.mnemonic} {i.op_str}' for i in ins)
            verified=rva in decoded[bound[0]]
        refs.append({'name':targets[target],'rva':hex(rva),'function':hex(bound[0]) if bound else None,'boundary_verified':verified})
report={'sha256':expected,'scope':'RIP LEA/MOV subset, name references are not event handlers',
    'strings':[{'rva':hex(k),'name':v} for k,v in targets.items()],'references':refs}
(ROOT/f'research/{prefix}_code_refs.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(ROOT/f'research/{prefix}_code_disassembly.txt').write_text('\n'.join(listing),encoding='utf-8')
print(json.dumps(report,indent=2))
