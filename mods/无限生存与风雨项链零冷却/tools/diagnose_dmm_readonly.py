"""Read existing ASI state without calling exports or modifying the process."""
import ctypes as c
import json
import hashlib
from pathlib import Path
import pefile
import capstone
from memory_readonly import K, ModuleEntry, snapshot, find_game, Reader

game=find_game()
assert game, 'Game not running'
pid,base,size,path=game
r=Reader(pid,base,size)
mods=[]
h=snapshot(0x18,pid)
e=ModuleEntry();e.size=c.sizeof(e)
ok=K.Module32FirstW(h,c.byref(e))
while ok:
    if e.name.lower().endswith('.asi'):mods.append((e.name,int(e.base),e.path))
    ok=K.Module32NextW(h,c.byref(e))
K.CloseHandle(h)
report={'pid':pid,'modules':[x[0] for x in mods],'states':{}}
class MBI(c.Structure):
    _fields_=[('BaseAddress',c.c_void_p),('AllocationBase',c.c_void_p),('AllocationProtect',c.c_ulong),('PartitionId',c.c_ushort),('RegionSize',c.c_size_t),('State',c.c_ulong),('Protect',c.c_ulong),('Type',c.c_ulong)]
K.VirtualQueryEx.argtypes=[c.c_void_p,c.c_void_p,c.POINTER(MBI),c.c_size_t];K.VirtualQueryEx.restype=c.c_size_t
qh=K.OpenProcess(0x410,False,pid)
assert qh
at=base+0x1718140-0x7fffffff;regions=[]
while at<base+0x1718140+0x7fffffff:
    mbi=MBI()
    if not K.VirtualQueryEx(qh,at,c.byref(mbi),c.sizeof(mbi)):break
    regions.append({'base':hex(mbi.BaseAddress or 0),'size':hex(mbi.RegionSize),'state':hex(mbi.State),'protection':hex(mbi.Protect)})
    at=(mbi.BaseAddress or 0)+mbi.RegionSize
K.CloseHandle(qh)
report['near_target_regions']=regions
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
for name,addr,p in mods:
    if name.lower()!='crimsonsurvival.asi':continue
    report['asi_sha256']=hashlib.sha256(Path(p).read_bytes()).hexdigest()
    pe=pefile.PE(p)
    starts=[s for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name==b'SurvivalStartResources']
    dis=[]
    for ins in md.disasm(pe.get_data(starts[0].address,5000),addr+starts[0].address):
        line=hex(ins.address-addr)+' '+ins.mnemonic+' '+ins.op_str
        for op in ins.operands:
            if op.type==capstone.x86.X86_OP_MEM and op.mem.base==capstone.x86.X86_REG_RIP:
                at=ins.address+ins.size+op.mem.disp
                try:line+=' LIVE='+r.read(at,op.size).hex()
                except OSError:pass
        dis.append(line)
    (Path(__file__).resolve().parents[1]/'research/dmm-start-disassembly.txt').write_text('\n'.join(dis),encoding='utf-8')
    for s in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        n=s.name.decode() if s.name else ''
        if not any(x in n for x in ['State','Active','Flags','Changes','InitializationResult','HookCalls','OwnedCalls','Preparation']):continue
        code=r.read(addr+s.address,32)
        out={'instructions':[]}
        for ins in md.disasm(code,addr+s.address):
            out['instructions'].append(ins.mnemonic+' '+ins.op_str)
            for op in ins.operands:
                if op.type==capstone.x86.X86_OP_MEM and op.mem.base==capstone.x86.X86_REG_RIP:
                    at=ins.address+ins.size+op.mem.disp
                    out['value']=int.from_bytes(r.read(at,op.size),'little')
            if ins.mnemonic=='ret':break
        report['states'][n]=out
r.close()
dest=Path(__file__).resolve().parents[1]/'research/dmm-live-diagnostic.json'
dest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='near_target_regions'},indent=2,ensure_ascii=False))
