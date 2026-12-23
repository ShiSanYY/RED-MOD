"""Read-only static xrefs in the exact 2850 EXE. No discovered code is executed."""
import bisect
import hashlib
import json
import re
import struct
import argparse
from pathlib import Path
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/campfire-update'
NAMES = ('ClientGimmickActorComponent::sceneObjectCreateAndAddToLevel()',
         'updateActorManager_CreateSceneObject_GimmickActorComponent',
         'RemoveDiscoveredLevelGimmickSceneObject', 'GimmickSpawnDataComponent',
         'GimmickSpawn', 'UnspawnTargetGimmick', 'SceneObjectManager::createSceneObjectFrom()',
         'CreateSceneObjectFromProcessedDesc', 'TaskCallback<TaskCreateSceneObjectCompleteDelegate>')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--name',action='append')
    parser.add_argument('--output',default='native-paths')
    args=parser.parse_args()
    if not re.fullmatch('[a-z0-9-]{1,64}',args.output):raise ValueError('Invalid output name')
    names=args.name or NAMES
    if len(names)>16:raise ValueError('Too many names')
    data = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
    if hashlib.sha256(data).hexdigest() != 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':
        raise ValueError('Wrong game build')
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    functions = sorted((e.struct.BeginAddress, e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [f[0] for f in functions]
    targets = {}
    for name in names:
        for m in re.finditer(re.escape(name.encode() + b'\0'), data):
            targets[pe.get_rva_from_offset(m.start())] = name
    rows = []
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    for sec in pe.sections:
        if not sec.Characteristics & 0x20000000:
            continue
        raw = sec.get_data()
        for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d][\s\S]{4}', raw):
            rva = sec.VirtualAddress + m.start()
            target = rva + 7 + struct.unpack_from('<i', m.group(), 3)[0]
            if target not in targets:
                continue
            index = bisect.bisect_right(starts, rva) - 1
            if index < 0:
                continue
            begin, end = functions[index]
            if not begin <= rva < end:
                continue
            instructions = list(md.disasm(pe.get_data(begin, min(end-begin, 32768)), begin))
            if rva not in {i.address for i in instructions}:
                continue
            rows.append({'name': targets[target], 'xref': hex(rva), 'begin': hex(begin), 'end': hex(end),
                         'disassembly': [f'{i.address:x} {i.mnemonic} {i.op_str}' for i in instructions]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (args.output+'.json')).write_text(json.dumps(rows, indent=2), encoding='utf8')
    print(json.dumps([{k: v for k, v in row.items() if k != 'disassembly'} for row in rows]))


if __name__ == '__main__':
    main()
