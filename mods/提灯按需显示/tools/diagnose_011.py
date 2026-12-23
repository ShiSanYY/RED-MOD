"""Read exported counter operands and attachment state; never call game code."""
from observe import *
from probe_running_game import K,ModuleEntry,snapshot,c
import pefile,capstone
pid,base,size,path=find_game()
m=Reader(pid,base,size)
try:
    h=snapshot(0x18,pid);e=ModuleEntry();e.size=c.sizeof(e);mods=[]
    try:
        ok=K.Module32FirstW(h,c.byref(e))
        while ok:
            if 'lantern' in e.name.lower():mods.append((int(e.base),e.path))
            ok=K.Module32NextW(h,c.byref(e))
    finally:K.CloseHandle(h)
    report={'pid':pid,'read_only':True,'modules':[],'observation':observe(m,base)}
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
    for addr,file in mods:
        data=Path(file).read_bytes();pe=pefile.PE(data=data)
        row={'path':file,'base':hex(addr),'sha256':hashlib.sha256(data).hexdigest(),'counters':{}}
        for export in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if not export.name or not export.name.startswith(b'Lantern'):continue
            ins=list(md.disasm(m.read(addr+export.address,24),addr+export.address))
            first=next((x for x in ins[:4] if x.mnemonic=='mov' and len(x.operands)==2 and x.operands[1].type==capstone.x86.X86_OP_MEM and x.operands[1].mem.base==capstone.x86.X86_REG_RIP),ins[0])
            if first.mnemonic=='mov' and len(first.operands)==2 and first.operands[1].type==capstone.x86.X86_OP_MEM and first.operands[1].mem.base==capstone.x86.X86_REG_RIP:
                op=first.operands[1];at=first.address+first.size+op.mem.disp
                row['counters'][export.name.decode()]=int.from_bytes(m.read(at,op.size),'little')
            else:row['counters'][export.name.decode()]={'instructions':[f'{x.mnemonic} {x.op_str}' for x in ins[:4]]}
        report['modules'].append(row)
finally:m.close()
out=ROOT/'research'/('diagnosis-011-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
out.write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps({'file':str(out),**report},indent=2))
