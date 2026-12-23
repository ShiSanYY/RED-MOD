import pefile,struct
p=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True);base=p.OPTIONAL_HEADER.ImageBase
for off in (8,0x210,0x218,0x248):print('meshvt',hex(off),hex(struct.unpack('<Q',p.get_data(0x5a33e40+off,8))[0]-base))
print('material name',p.get_data(0x2cbb34b+0x2805585,80))
print('curves',[(i,hex(struct.unpack('<I',p.get_data(0x1298120+i*4,4))[0])) for i in (2,5,8,30,31)])
