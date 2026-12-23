"""Inspect selected static vtable RTTI and method slots in the pinned EXE."""
import hashlib,json,struct,sys
from pathlib import Path
import pefile
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong EXE')
pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
if not 1<=len(sys.argv[1:])<=8:raise ValueError('Expected 1-8 vtables')
for arg in sys.argv[1:]:
    vt=int(arg,16);col=struct.unpack('<Q',pe.get_data(vt-8,8))[0]-base
    sig,sub,cd,typ,h,selfr=struct.unpack('<6I',pe.get_data(col,24))
    if sig!=1 or selfr!=col:raise ValueError('Invalid RTTI')
    name=pe.get_data(typ+16,200).split(b'\0',1)[0].decode('ascii')
    methods=[]
    for i in range(101 if vt==0x5751dd8 else 24):
        value=struct.unpack('<Q',pe.get_data(vt+i*8,8))[0]
        rva=value-base
        executable=any(s.Characteristics&0x20000000 and s.VirtualAddress<=rva<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections)
        methods.append({'slot':hex(i*8),'value':hex(rva) if executable else hex(value),'executable':executable})
    result={'vtable':hex(vt),'name':name,'subobject':sub,'methods':methods,
            'limit':'Slots after the first non-code value may belong to adjacent data.'}
    (OUT/f'vtable-{vt:x}.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))
