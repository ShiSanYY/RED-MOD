"""Extract a relocation-free native setter from the pinned project EXE for a private fixture."""
import hashlib, json, sys
from pathlib import Path
import capstone, pefile

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
if not out.is_relative_to((root/'build').resolve()):raise ValueError('Project build output required')
raw=(Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')).read_bytes()
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Pinned copy differs')
pe=pefile.PE(data=raw,fast_load=True);start=0x3f6980;end=0x3f6aa1;code=pe.get_data(start,end-start)
decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);decoder.detail=True
instructions=list(decoder.disasm(code,start))
if sum(i.size for i in instructions)!=len(code) or instructions[-1].mnemonic!='ret':raise ValueError('Incomplete decode')
for ins in instructions:
    for op in ins.operands:
        if op.type==capstone.CS_OP_MEM and op.mem.base==capstone.x86_const.X86_REG_RIP:raise ValueError('RIP-relative dependency')
    if ins.group(capstone.CS_GRP_CALL) or ins.group(capstone.CS_GRP_JUMP):
        if ins.operands[0].type==capstone.CS_OP_IMM and not start<=ins.operands[0].imm<end:raise ValueError('External direct branch')
out.mkdir(parents=True,exist_ok=True)
(out/'equipment_enable_native.bin').write_bytes(code)
print(json.dumps({'source_sha256':expected,'rva':hex(start),'bytes':len(code),'relocation_free':True}))
