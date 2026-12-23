"""Read hash-pinned project EXE RTTI; reports are static candidates only."""
import argparse,hashlib,json,re,struct
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--type',action='append',required=True);p.add_argument('--prefix',required=True);args=p.parse_args()
ROOT=Path(__file__).resolve().parents[1]
if not re.fullmatch('[a-z0-9_]{1,48}',args.prefix) or len(args.type)>8:raise ValueError('Invalid bounds')
data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
pe=pefile.PE(data=data,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase;found=[]
for name in args.type:
    for match in re.finditer(re.escape(('.?AV'+name+'@pa@@\0').encode()),data):
        descriptor=pe.get_rva_from_offset(match.start())-16
        for ref in re.finditer(re.escape(struct.pack('<I',descriptor)),data):
            at=ref.start()-12
            if at<0:continue
            signature,offset,cd,typ,cls,self_rva=struct.unpack_from('<6I',data,at)
            if signature!=1 or self_rva!=pe.get_rva_from_offset(at):continue
            for v in re.finditer(re.escape(struct.pack('<Q',base+self_rva)),data):
                table=pe.get_rva_from_offset(v.start())+8;methods=[]
                for i in range(80):
                    target=struct.unpack('<Q',pe.get_data(table+i*8,8))[0]-base
                    if not any(s.Characteristics&0x20000000 and s.VirtualAddress<=target<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections):break
                    methods.append({'slot':hex(i*8),'rva':hex(target)})
                found.append({'name':name,'vtable':hex(table),'offset':offset,'methods':methods})
out=ROOT/'research'/(args.prefix+'.json');out.write_text(json.dumps(found,indent=2),encoding='utf-8');print(json.dumps(found,indent=2))
