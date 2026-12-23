"""Reviewed native slots, switch tables and resource-commit entry evidence."""
from audit_2949 import *
import pefile,struct,re
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from compare_flow import compare

def main():
    p=pefile.PE(str(OLD),fast_load=True);q=pefile.PE(str(NEW),fast_load=True)
    d=json.loads((OUT/'relocation-evidence.json').read_text('utf8'));records={}
    def add(a,b,e):d[hex(a)]={'new':hex(b),'evidence':e};records[hex(a)]=d[hex(a)]
    for vt,slots in [(0x5b4c508,[0x2e8,0x2f0]),(0x5b96800,[0x2e8,0x2f0])]:
        assert int(d[hex(vt)]['new'],16)==vt
        for slot in slots:
            a=struct.unpack('<Q',p.get_data(vt+slot,8))[0]-p.OPTIONAL_HEADER.ImageBase
            b=struct.unpack('<Q',q.get_data(vt+slot,8))[0]-q.OPTIONAL_HEADER.ImageBase
            add(a,b,'RTTI-identified vtable '+hex(vt)+' slot '+hex(slot))
            save(OUT/('slot-'+hex(a)+'.json'),compare(p,q,a,b))
    # Bone switch table entries reference independently mapped exact branch sites.
    for a,target in [(0x1325de0,0x13259a2),(0x1325e38,0x1325d9c)]:
        b=a+16
        assert struct.unpack('<I',p.get_data(a,4))[0]==target
        assert struct.unpack('<I',q.get_data(b,4))[0]==int(d[hex(target)]['new'],16)
        add(a,b,'native bone switch entry; independent target '+hex(target))
    # Resource commit's protected prologue changed its constant encoding.
    # First six overwritten bytes and calling registers remain identical; full
    # new disassembly plus runtime constant are a required additional gate.
    a=0xcaf70fb;b=0xc7443ab
    assert p.get_data(a,6)==q.get_data(b,6)==bytes.fromhex('535556574156')
    assert p.get_data(a-11,11)==q.get_data(b-11,11)
    add(a,b,'matching parameter saves/prologue/clamp/threshold writes and 17b40d0 evaluation; native constant requires live check')
    md=Cs(CS_ARCH_X86,CS_MODE_64)
    (OUT/'resource-commit.txt').write_text('\n'.join(hex(i.address)+' '+i.mnemonic+' '+i.op_str for i in md.disasm(q.get_data(b-11,0x230),b-11)),encoding='utf8')
    # The removal observer can be resolved from its full native target prefix.
    target=0x108ed900;newtarget=0x101ef9f0
    assert p.get_data(target,9)==q.get_data(newtarget,9)==bytes.fromhex('40534883ec204889cb')
    for a,b in [(0x28f2bf0,0x28f2c00)]:
        assert a+5+struct.unpack('<i',p.get_data(a+1,4))[0]==target
        assert b+5+struct.unpack('<i',q.get_data(b+1,4))[0]==newtarget
        add(a,b,'removal entry direct E9; verified callee body below');add(target,newtarget,'removal E9 target')
        save(OUT/'removal-flow.json',compare(p,q,a,b))
    # Preserve clock global location pending independent live record/type checks.
    # Native reference encodings are retained as evidence, not assumed from source.
    refs=[]
    for pe,tag in [(p,'old'),(q,'new')]:
        for s in pe.sections:
            if not s.Characteristics&0x20000000:continue
            raw=s.get_data()
            for m in re.finditer(rb'[\x48\x4c][\x8b\x8d][\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....)',raw,re.S):
                at=s.VirtualAddress+m.start()
                if at+7+struct.unpack('<i',m[1])[0]==0x6d6e410:refs.append({'build':tag,'instruction':hex(at),'bytes':pe.get_data(at,24).hex()})
    assert any(r['build']=='new' for r in refs)
    add(0x6d6e410,0x6d6e410,'native RIP references in both builds; live clock record gate required');save(OUT/'CLOCK-REFERENCES.json',refs)
    # Add build-generated native guard dependencies omitted by old include resolver.
    guards=(ROOT/'mods/冥想功能/build/game-2944/entity_guards.hpp').read_text('utf8')
    missing=[]
    for key in re.findall(r'\{(0x[0-9a-f]+), \{',guards):
        if key in d:continue
        a=int(key,16)
        # Direct targets of already verified entry branches.
        for k,v in list(d.items()):
            x=int(k,16);y=int(v['new'],16)
            if p.get_data(x,1)==q.get_data(y,1)==b'\xe9' and x+5+struct.unpack('<i',p.get_data(x+1,4))[0]==a:
                add(a,y+5+struct.unpack('<i',q.get_data(y+1,4))[0],'direct E9 target of '+k);break
        if key not in d:missing.append(key)
    save(OUT/'REVIEWED-MAP.json',records);save(OUT/'relocation-evidence.json',d)
    save(OUT/'EXTRA-GUARDS-PENDING.json',missing)
    print('Additional mapping',len(records),'entity guards unresolved',missing)

if __name__=='__main__':main()
