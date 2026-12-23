from audit_2949 import *
import pefile,re,struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,CS_GRP_CALL,CS_GRP_JUMP
from capstone.x86 import X86_OP_MEM,X86_REG_RIP

def main():
    old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
    md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
    codes=[(s.VirtualAddress,s.get_data()) for s in new.sections if s.Characteristics&0x20000000]
    def match(a,length):
        buf=bytearray();mask=set()
        for i in md.disasm(old.get_data(a,length+16),a):
            pos=len(buf);buf.extend(i.bytes)
            if any(o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP for o in i.operands):mask.update(range(pos+i.disp_offset,pos+i.disp_offset+i.disp_size))
            if i.group(CS_GRP_CALL) or i.group(CS_GRP_JUMP):mask.update(range(pos+i.imm_offset,pos+i.imm_offset+i.imm_size))
            if len(buf)>=length:break
        if len(buf)<length:return []
        pattern=b''.join(b'.' if j in mask else re.escape(bytes([v])) for j,v in enumerate(buf))
        hits=[]
        for r,code in codes:
            hits.extend(r+m.start() for m in re.finditer(pattern,code,re.S))
            if len(hits)>10:break
        return hits
    d=json.loads((OUT/'relocation-evidence.json').read_text('utf8'));records={}
    unresolved=json.loads((OUT/'UNRESOLVED.json').read_text('utf8'))
    # Additional independent native evidence from the 2944 failure postmortem.
    targets=[int(k,16) for k in unresolved if k not in ('0x1325de0','0x1325e38','0x6d6e410')]+[0x2c7beec,0x10c7bded]
    if (OUT/'EXTRA-GUARDS-PENDING.json').exists():targets += [int(k,16) for k in json.loads((OUT/'EXTRA-GUARDS-PENDING.json').read_text('utf8'))]
    for a in targets:
        for length in (64,48,32,24,16):
            hits=match(a,length)
            if len(hits)==1:
                d[hex(a)]={'new':hex(hits[0]),'evidence':'unique native masked context','length':length};records[hex(a)]=d[hex(a)];break
    # Locate unmapped protected functions by exact vtable references, using the
    # unchanged RTTI-containing data section location only after checking neighbors.
    for a in [int(k,16) for k in unresolved if k not in d]:
        if a==0x6d6e410:continue
        refs=[]
        for sec in old.sections:
            if sec.Characteristics&0x20000000:continue
            for m in re.finditer(re.escape(struct.pack('<Q',old.OPTIONAL_HEADER.ImageBase+a)),sec.get_data()):
                slot=sec.VirtualAddress+m.start()
                np=struct.unpack('<Q',new.get_data(slot,8))[0]-new.OPTIONAL_HEADER.ImageBase
                if not 0x1000<np<0x171ac000:continue
                # Neighbor function pointers must agree with independently mapped identities.
                neighbors=[]
                for delta in (-16,-8,8,16):
                    op=struct.unpack('<Q',old.get_data(slot+delta,8))[0]-old.OPTIONAL_HEADER.ImageBase
                    nq=struct.unpack('<Q',new.get_data(slot+delta,8))[0]-new.OPTIONAL_HEADER.ImageBase
                    if hex(op) in d and int(d[hex(op)]['new'],16)==nq:neighbors.append(hex(op))
                if neighbors:refs.append({'slot':hex(slot),'target':hex(np),'verified_neighbors':neighbors})
        vals={r['target'] for r in refs}
        if len(vals)==1:d[hex(a)]={'new':next(iter(vals)),'evidence':'native vtable with independently mapped neighbors','references':refs};records[hex(a)]=d[hex(a)]
    # Time registry: read-only global references with a unique 24-byte context.
    a=0x6d6e410;refs=[]
    for sec in old.sections:
        if not sec.Characteristics&0x20000000:continue
        for m in re.finditer(rb'[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....)',sec.get_data(),re.S):
            at=sec.VirtualAddress+m.start()
            if at+7+struct.unpack('<i',m[1])[0]!=a:continue
            hits=match(at,24)
            if len(hits)==1:
                i=next(md.disasm(new.get_data(hits[0],15),hits[0]));o=next(o for o in i.operands if o.type==X86_OP_MEM and o.mem.base==X86_REG_RIP)
                refs.append({'old_instruction':hex(at),'new_instruction':hex(hits[0]),'target':hex(i.address+i.size+o.mem.disp)})
                if len(refs)>=3:break
        if len(refs)>=3:break
    if len({r['target'] for r in refs})==1:d[hex(a)]={'new':refs[0]['target'],'evidence':'unique native time-registry contexts','references':refs};records[hex(a)]=d[hex(a)]
    save(OUT/'EXTRA.json',records);save(OUT/'relocation-evidence.json',d)
    print(json.dumps(records,ensure_ascii=False,indent=2));print('unresolved',[k for k in unresolved if k not in d])

if __name__=='__main__':main()
