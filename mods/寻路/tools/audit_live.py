"""Read-only module and map slot inventory; never installs or writes hooks."""
import sys, json, hashlib, struct, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'tools/maintenance'))
sys.path.insert(0,str(ROOT.parents[1]/'mods/存档装备齿轮添加/build/python-deps'))
import pefile, capstone
from capstone.x86_const import X86_OP_MEM,X86_REG_RIP
import live_conflict_audit as a
pid=a.process_id();mods=a.modules(pid)
g=next(x for x in mods if x['name'].lower()=='crimsondesert.exe')
h=a.K.OpenProcess(0x410,False,pid)
if not h:raise RuntimeError('OpenProcess read-only failed')
r={'pid':pid,'modules':mods,'asi':[],'slots':[], 'hook_ranges':json.loads((ROOT.parents[1]/'research/update-2949/HOOK-RANGES.json').read_text(encoding='utf8'))['hooks']}
expected={}
packages=list((ROOT.parents[1]/'mods').glob('*/dist/*.zip'))
if '--connector' in sys.argv:packages+=list((ROOT/'build/test-delivery').glob('*.zip'))
for package in packages:
    with zipfile.ZipFile(package) as z:
        for n in z.namelist():
            if n.endswith('.asi'):expected[Path(n).name]=dict(package=str(package),sha256=hashlib.sha256(z.read(n)).hexdigest())
dis=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);dis.detail=True
try:
    for m in mods:
        if m['name'].lower().endswith('.asi'):
            digest=hashlib.sha256(Path(m['path']).read_bytes()).hexdigest()
            assert digest==expected[m['name']]['sha256']
            pe=pefile.PE(m['path']);values={}
            for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                if not e.name:continue
                code=pe.get_data(e.address,48);ins=[]
                for i in dis.disasm(code,e.address):
                    ins.append(i)
                    if i.mnemonic=='ret':break
                reads=[(i.address+i.size+i.operands[1].mem.disp,i.operands[1].size) for i in ins if i.mnemonic in ('mov','movzx') and len(i.operands)==2 and i.operands[1].type==X86_OP_MEM and i.operands[1].mem.base==X86_REG_RIP]
                body=ins
                if len(ins)>=5 and [(i.mnemonic,i.op_str) for i in ins[:2]]==[('push','rbp'),('mov','rbp, rsp')] and (ins[-2].mnemonic,ins[-2].op_str)==('pop','rbp'):body=ins[2:-2]+ins[-1:]
                if len(reads)!=1 or ins[-1].mnemonic!='ret' or any(i.mnemonic not in ('mov','movzx','ret','nop') for i in body):continue
                rv,n=reads[0];assert n in (1,2,4,8) and 0<rv<pe.OPTIONAL_HEADER.SizeOfImage
                length=ins[-1].address+ins[-1].size-e.address
                assert a.read(h,m['base']+e.address,length)==code[:length]
                values[e.name.decode()]=int.from_bytes(a.read(h,m['base']+rv,n),'little')
            r['asi'].append(dict(m,sha256=digest,delivered=expected[m['name']],diagnostics=values))
    for slot,fn in [(0x566ff90,0xda8ff0),(0x5674520,0xe13d80)]:
        ptr=struct.unpack('<Q',a.read(h,g['base']+slot,8))[0]
        own=next((m for m in r['asi'] if m['name'].lower()=='xunlu.asi'),None)
        own_callback=bool(own and ptr==own['base']+({0x566ff90:0x151d50,0x5674520:0x152780}[slot]))
        r['slots'].append(dict(rva=hex(slot),size=8,type='vtable pointer replacement',expected=hex(g['base']+fn),actual=hex(ptr),original=ptr==g['base']+fn,known_xunlu_callback=own_callback,entry_bytes=a.read(h,g['base']+fn,68).hex(),overlap=[x for x in r['hook_ranges'] if int(x['rva'],16)<slot+8 and int(x['rva'],16)+x['audit_bytes']>slot]))
finally:a.K.CloseHandle(h)
output=ROOT/('research/dashed-connector/live-before.json' if '--connector' in sys.argv else 'research/compat-2949/live-before.json')
output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'pid':pid,'asi':[{k:x[k] for k in ['name','diagnostics']} for x in r['asi']],'slots':r['slots']},ensure_ascii=False,indent=2))
