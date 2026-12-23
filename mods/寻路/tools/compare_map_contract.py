"""Independent old/current native-code evidence for the original map contract."""
from pathlib import Path
import sys, struct, json, hashlib, difflib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parents[1]/'mods/存档装备齿轮添加/build/python-deps'))
import capstone, pefile
OUT=ROOT/'research/original-8.0.1'
mod=pefile.PE(str(ROOT/'original/CrimsonRoute.asi'))
old_path=ROOT.parents[1]/'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
new_path=Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
old_bytes=old_path.read_bytes(); new_bytes=new_path.read_bytes()
assert hashlib.sha256(old_bytes).hexdigest()=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
assert hashlib.sha256(new_bytes).hexdigest()=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
old=pefile.PE(data=old_bytes,fast_load=True); new=pefile.PE(data=new_bytes,fast_load=True)
needle=mod.get_data(0x485d40,68*16)
pairs=[struct.unpack_from('<QQ',needle,i*16) for i in range(68)]
assert pairs==[(i,v) for i,(_,v) in enumerate(pairs)]
pattern=bytes(v for _,v in pairs)
def find(p):
    hits=[]
    for s in p.sections:
        if not s.Characteristics & 0x20000000:continue
        d=s.get_data();pos=0
        while True:
            hit=d.find(pattern,pos)
            if hit<0:break
            hits.append(s.VirtualAddress+hit);pos=hit+1
    assert len(hits)==1,hits
    return hits[0]
old_rva=find(old);new_rva=find(new)
c=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
def listing(p,rva):
    return [f'{addr-rva:04x} {mn} {op}' for addr,size,mn,op in c.disasm_lite(p.get_data(rva,0x800),rva)]
a=listing(old,old_rva);b=listing(new,new_rva)
(OUT/'map-native-old.asm').write_text('\n'.join(a),encoding='utf8')
(OUT/'map-native-current.asm').write_text('\n'.join(b),encoding='utf8')
(OUT/'map-native.diff').write_text('\n'.join(difflib.unified_diff(a,b,fromfile='2944 map update',tofile='2949 map update')),encoding='utf8')
checks=[]
for label,delta,prefix in [('state_byte',0xf0,bytes.fromhex('44 38 b7')),('float_field',0x148,bytes.fromhex('c5 fa 10 8f')),('pointer_field',0x160,bytes.fromhex('48 8b 9f')),('float_field_2',0x158,bytes.fromhex('c5 fa 10 b7')),('pointer_field_2',0x128,bytes.fromhex('48 8b 8f'))]:
    expected=struct.unpack('<Q',mod.get_data(0x48a280+delta,8))[0]
    row=dict(label=label,profile_offset=hex(delta),expected=hex(expected))
    for name,p,rva in [('old',old,old_rva),('current',new,new_rva)]:
        d=p.get_data(rva,0x800)
        matches=[]
        for i in range(len(d)-len(prefix)-3):
            if d[i:i+len(prefix)]==prefix:
                value=struct.unpack_from('<I',d,i+len(prefix))[0]
                matches.append(dict(instruction_rva=hex(rva+i),displacement=hex(value)))
        row[name]=matches
    checks.append(row)
report=dict(old_source=str(old_path),old_sha256=hashlib.sha256(old_bytes).hexdigest(),current_source=str(new_path),current_sha256=hashlib.sha256(new_bytes).hexdigest(),old_update_rva=hex(old_rva),current_update_rva=hex(new_rva),checks=checks,note='Native instruction evidence only; names describe access type, not verified UI semantics. Not a patch manifest.')
(OUT/'map-contract.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
