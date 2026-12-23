import argparse,json,time,hashlib
import pefile,capstone
import native_loader as loader
from memory_readonly import find_game,Reader
p=argparse.ArgumentParser();p.add_argument('--load',action='store_true');p.add_argument('--version',choices=['v1','v2'],default='v1');args=p.parse_args()
out=loader.ROOT/f'build/startup-probe-{args.version}';dll=out/('StartupProbe.dll' if args.version=='v1' else 'StartupProbeV2.dll')
loader.TRIAL=out;loader.DLL=dll
game=find_game();assert game
pid,base,size,_=game
manifest=out/'BUILD.json'
if not manifest.exists():manifest.write_text(json.dumps({'dll_sha256':hashlib.sha256(dll.read_bytes()).hexdigest()}),encoding='utf-8')
report=loader.run(pid,load=args.load)
if args.load and report.get('result')=='module_mapped':
    pe=pefile.PE(str(dll));export=next(s for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name==b'StartupProbeResult')
    addr=int(report['mapped_base'],16)+export.address
    r=Reader(pid,base,size);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
    ins=next(i for i in md.disasm(r.read(addr,32),addr) if any(o.type==capstone.x86.X86_OP_MEM and o.mem.base==capstone.x86.X86_REG_RIP for o in i.operands))
    operand=next(o for o in ins.operands if o.type==capstone.x86.X86_OP_MEM)
    data=ins.address+ins.size+operand.mem.disp
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        status=int.from_bytes(r.read(data,4),'little')
        if status!=0xffffffff:break
        time.sleep(.05)
    report['probe_status']=status;r.close()
(out/f'probe-{pid}-{time.time_ns()}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
