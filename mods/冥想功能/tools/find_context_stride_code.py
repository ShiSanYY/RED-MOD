"""Static opcode candidates for 276-byte indexing; no runtime calls."""
import hashlib
import json
import re
from pathlib import Path
import pefile
import capstone
ROOT=Path(__file__).resolve().parents[1]
data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected=json.loads((ROOT/'research/executable_inspection.json').read_text())['sha256']
if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('EXE mismatch')
pe=pefile.PE(data=data,fast_load=True)
cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
hits=[]
for s in pe.sections:
    if not s.Characteristics&0x20000000:continue
    raw=s.get_data()
    for m in re.finditer(rb'\x69[\xc0-\xff]\x14\x01\x00\x00',raw):
        start=m.start()
        if start and 0x40<=raw[start-1]<=0x4f:start-=1
        rva=s.VirtualAddress+start
        ins=next(cs.disasm(raw[start:start+15],pe.OPTIONAL_HEADER.ImageBase+rva,count=1),None)
        if ins and ins.mnemonic=='imul' and ins.op_str.endswith('0x114'):
            hits.append({'rva':hex(rva),'instruction':ins.mnemonic+' '+ins.op_str})
(ROOT/'research/context_stride_code_candidates.json').write_text(json.dumps(hits,indent=2),encoding='utf-8')
print(json.dumps(hits,indent=2))
