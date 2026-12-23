"""Match selected virtual function slots through complete-object RTTI identity."""
from audit_2944 import *

def main():
 old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True);base=old.OPTIONAL_HEADER.ImageBase;raw=new.__data__;rows=[]
 for slot in map(lambda x:int(x,16),sys.argv[1:]):
  for vt in range(slot,slot-0x500,-8):
   try:
    col=struct.unpack('<Q',old.get_data(vt-8,8))[0]-base
    sig,offset,cd,typ,cls,selfr=struct.unpack('<6I',old.get_data(col,24))
    if sig!=1 or selfr!=col:continue
    name=old.get_data(typ+16,400).split(b'\0')[0]
    if not name.startswith(b'.?A'):continue
    hits=[]
    for match in re.finditer(re.escape(name+b'\0'),raw):
     td=new.get_rva_from_offset(match.start())-16
     for ref in re.finditer(re.escape(struct.pack('<I',td)),raw):
      at=ref.start()-12
      if at<0:continue
      fields=struct.unpack_from('<6I',raw,at)
      if fields[:3]!=(1,offset,cd) or fields[5]!=new.get_rva_from_offset(at):continue
      for v in re.finditer(re.escape(struct.pack('<Q',base+fields[5])),raw):hits.append(new.get_rva_from_offset(v.start())+8)
    hits=sorted(set(hits));assert len(hits)==1,(hex(slot),name,hits)
    nslot=hits[0]+slot-vt;target=struct.unpack('<Q',new.get_data(nslot,8))[0]-base
    row={'old_slot':hex(slot),'old_table':hex(vt),'type':name.decode(),'new_table':hex(hits[0]),'new_slot':hex(nslot),'target':hex(target),'old_target':hex(struct.unpack('<Q',old.get_data(slot,8))[0]-base)}
    rows.append(row);print(row);break
   except (struct.error,pefile.PEFormatError):continue
  else:raise ValueError('No table identity '+hex(slot))
 save(OUT/'VTABLE-SLOTS.json',rows)

if __name__=='__main__':main()
