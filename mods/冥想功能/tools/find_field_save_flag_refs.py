"""Static operand leads for FieldGimmickSaveData's saveByCheat offset.

Matching a displacement does NOT prove the base object type.
"""
import bisect,hashlib,json,struct
from pathlib import Path
import pefile
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong EXE')
pe=pefile.PE(data=data,fast_load=True);pe.parse_data_directories(directories=[3])
bounds=sorted((e.struct.BeginAddress,e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
starts=[a for a,b in bounds];md=Cs(CS_ARCH_X86,CS_MODE_64);cache={};results=[]
for section in pe.sections:
    if not section.Characteristics&0x20000000:continue
    raw=section.get_data();needle=struct.pack('<I',0x25d);at=raw.find(needle)
    while at>=0:
        rva=section.VirtualAddress+at;idx=bisect.bisect_right(starts,rva)-1
        if idx>=0:
            begin,end=bounds[idx]
            if begin<=rva<end and end-begin<=32768:
                if begin not in cache:
                    cache[begin]=list(md.disasm(pe.get_data(begin,end-begin),begin))
                instructions=cache[begin]
                for i,ins in enumerate(instructions):
                    if ins.address<=rva<ins.address+ins.size and '0x25d]' in ins.op_str:
                        results.append({'function':hex(begin),'at':hex(ins.address),
                                        'instructions':[f'{x.address:x} {x.mnemonic} {x.op_str}' for x in instructions[max(0,i-8):i+9]]})
                        break
        at=raw.find(needle,at+1)
(OUT/'save-flag-offset-leads.json').write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps({'count':len(results),'functions':sorted({r['function'] for r in results})}))
