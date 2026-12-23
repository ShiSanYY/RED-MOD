from capture_scene import *
g=find_game();r=Reader(*g[:3]);p=sorted((ROOT/'mods/马上武器安放/research/placement-studio').glob('*mounted.json'))[-1]
d=json.loads(p.read_text('utf8'));assert d['pid']==g[0]
try:
 for c in d['horse_scenes'][0]['components'][:2]:
  r.bytes_read=0;address=int(c['address'],16);print('COMP',c['address'])
  for off in (0xb8,0xd8,0xe8,0x1c0):
   value=r.ptr(address+off);print(hex(off),hex(value))
   if not value:continue
   try:
    raw=r.read(value,128);print(raw.hex())
    for i in (0,0x18,0x28):
     ptr=struct.unpack_from('<Q',raw,i)[0]
     if ptr<0x10000:continue
     try:print(' child',hex(i),hex(ptr),r.read(ptr,160).hex())
     except (ValueError,OSError):pass
   except (ValueError,OSError):pass
finally:r.close()
