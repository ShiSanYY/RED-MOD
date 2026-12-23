import pefile,struct,sys
p=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
for arg in sys.argv[1:]:
 target=int(arg,16);hits=[]
 for s in p.sections:
  if not s.Characteristics&0x20000000:continue
  d=s.get_data();start=0
  while True:
   i=d.find(b'\xe8',start)
   if i<0 or i+5>len(d):break
   if s.VirtualAddress+i+5+struct.unpack_from('<i',d,i+1)[0]==target:hits.append(hex(s.VirtualAddress+i))
   start=i+1
 print(arg,hits)
