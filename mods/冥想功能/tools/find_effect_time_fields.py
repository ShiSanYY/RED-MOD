"""Bounded instruction candidates; verify with CFG before treating them as code."""
from pathlib import Path
import hashlib,json,struct,bisect
import pefile,capstone
root=Path(__file__).resolve().parents[1]
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3]);base=pe.OPTIONAL_HEADER.ImageBase
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION);starts=[x[0] for x in bounds]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
begin,end=0x300da00,0x3016000;chunk=pe.get_data(begin,end-begin);found={}
for field in [0x170,0x168,0x244]:
    cursor=0;needle=struct.pack('<I',field)
    while True:
        at=chunk.find(needle,cursor)
        if at<0:break
        cursor=at+1
        for offset in range(max(0,at-10),at):
            ins=next(md.disasm(chunk[offset:offset+15],base+begin+offset,count=1),None)
            if not ins or not ins.mnemonic.startswith(('v','mov')) or offset+ins.size!=at+4:continue
            if not any(o.type==capstone.CS_OP_MEM and o.mem.disp==field for o in ins.operands):continue
            rva=begin+offset;i=bisect.bisect_right(starts,rva)-1
            bound=bounds[i] if i>=0 and rva<bounds[i][1] else None
            found[rva]={'rva':hex(rva),'instruction':ins.mnemonic+' '+ins.op_str,'unwind':hex(bound[0]) if bound else None}
rows=[found[x] for x in sorted(found)]
(root/'research/speed-effects-2850/time-field-instructions.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
