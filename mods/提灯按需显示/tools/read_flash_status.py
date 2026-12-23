"""Read exported counter storage without executing any target code."""
from pathlib import Path
import json, struct, hashlib
import pefile, capstone
from capstone.x86 import X86_OP_MEM, X86_REG_RIP
from sample_models_2976 import Reader, find_game, EXPECTED, MOD, sample

pid, base, size, path = find_game()
assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == EXPECTED
modules = json.loads((MOD / f'research/update-2976/FLASH-ACTIVE-MODULES-{pid}.json').read_text('utf-8-sig'))
module = next(m for m in modules if m['name'] == 'TiDengYinCang.asi')
assert hashlib.sha256(Path(module['path']).read_bytes()).hexdigest() == module['sha256']
pe = pefile.PE(module['path'], fast_load=True)
pe.parse_data_directories(directories=[0])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
r = Reader(pid, base, size)
result = {'pid': pid, 'asi_sha256': module['sha256'], 'access': 'PROCESS_VM_READ only', 'counters': {}}
try:
    for export in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if not export.name or not export.name.startswith(b'Lantern'):
            continue
        for ins in md.disasm(pe.get_data(export.address, 24), export.address):
            if ins.mnemonic == 'ret':
                break
            if ins.mnemonic == 'mov' and len(ins.operands) == 2:
                op = ins.operands[1]
                if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP and op.size in (4, 8):
                    rva = ins.address + ins.size + op.mem.disp
                    value = int.from_bytes(r.read(module['base'] + rva, op.size), 'little')
                    result['counters'][export.name.decode()] = value
    result['models'] = sample(r, base)
finally:
    r.close()
(MOD / f'research/update-2976/FLASH-STATUS-{pid}.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result))
