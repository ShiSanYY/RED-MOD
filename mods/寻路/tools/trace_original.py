"""Decode original code statically; produce cross references and function listings."""
from pathlib import Path
import sys, re, json, bisect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'mods/存档装备齿轮添加/build/python-deps'))
import capstone, pefile
P=pefile.PE(str(ROOT/'original/CrimsonRoute.asi'))
BASE=P.OPTIONAL_HEADER.ImageBase
OUT=ROOT/'research/original-8.0.1/code'
OUT.mkdir(exist_ok=True)
FUN=sorted((x.struct.BeginAddress,x.struct.EndAddress) for x in P.DIRECTORY_ENTRY_EXCEPTION)
START=[a for a,b in FUN]
def owner(rva):
    n=bisect.bisect_right(START,rva)-1
    return FUN[n] if n>=0 and rva<FUN[n][1] else None
C=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
C.skipdata=True
def listing(a,b):
    lines=[]
    for addr,size,mn,op in C.disasm_lite(P.get_data(a,b-a),BASE+a):
        extra=''
        match=re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]',op)
        if match:
            r=addr+size-BASE+int(match[2],16)*(1 if match[1]=='+' else -1)
            extra=f' ; mem RVA {r:x}'
            try:
                raw=P.get_data(r,180)
                if raw[1:2]==b'\0': s=raw.decode('utf-16le',errors='ignore').split('\0')[0]
                else: s=raw.split(b'\0')[0].decode('ascii',errors='replace')
                if len(s)>2 and all(c.isprintable() for c in s): extra+=' '+repr(s)
            except Exception: pass
        lines.append(f'{addr-BASE:08x} {mn} {op}{extra}')
    return '\n'.join(lines)
if len(sys.argv)>1:
    for arg in sys.argv[1:]:
        r=int(arg,16); f=owner(r)
        if not f: raise ValueError('No unwind function for '+arg)
        (OUT/f'{f[0]:x}.asm').write_text(listing(*f),encoding='utf8')
        print(hex(r),hex(f[0]),hex(f[1]),'saved')
    raise SystemExit()
keys=['ManageLocationsHotkey','ToggleHotkey','ManualRouteModifier','ModeHotkey','WorldRoute','AutoMove','AutomaticRouting','critical_signatures:','verified_entry_mismatch','CrimsonRoute.ini','.ini']
targets={}
for line in (ROOT/'research/original-8.0.1/strings.tsv').read_text(encoding='utf8').splitlines():
    off,enc,s=line.split('\t',2)
    if s in keys or s.startswith(('critical_signatures:','state=verified_entry_mismatch')):
        targets[P.get_rva_from_offset(int(off,16))]=s
refs=[]; calls=[]; functions=set()
for sec in P.sections:
    if not sec.Characteristics & 0x20000000: continue
    for addr,size,mn,op in C.disasm_lite(sec.get_data(),BASE+sec.VirtualAddress):
        rva=addr-BASE
        m=re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]',op)
        if m:
            dest=rva+size+int(m[2],16)*(1 if m[1]=='+' else -1)
            f=owner(rva)
            refs.append([rva,dest,f[0] if f else None,mn,op])
            if dest in targets and f: functions.add(f)
        if mn in ('call','jmp') and op.startswith('0x'):
            f=owner(rva)
            calls.append([rva,int(op,16)-BASE,f[0] if f else None,mn])
(OUT/'refs.json').write_text(json.dumps(refs),encoding='utf8')
(OUT/'calls.json').write_text(json.dumps(calls),encoding='utf8')
hits=[dict(rva=hex(a),target=hex(b),function=hex(f) if f else None,text=targets[b]) for a,b,f,m,o in refs if b in targets]
(OUT/'key-xrefs.json').write_text(json.dumps(hits,indent=2),encoding='utf8')
for f in functions: (OUT/f'{f[0]:x}.asm').write_text(listing(*f),encoding='utf8')
print(json.dumps(hits,indent=2))
