"""VM_READ only: native dye token table and material override lists, bounded per material."""
import sys,json,struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
prior=json.loads((ROOT/'research/live-models.json').read_text());g=find_game();assert g and g[0]==prior['pid']
names=['_dyeingColorMask'+s for s in 'RGB']+['_dyeingDetailLayerColorMask'+s for s in 'RGB']+['_dyeingCustomHighlightBitFlag']+['_dyeingCustomGrimeOpacityMask'+s for s in 'RGB']+['_dyeingCustomPropertyMask'+s for s in 'RGB']+['_hairDyeingColor','_hairFlag']+[stem+s for stem in ['_detailDiffuseMask','_detailNormalMask','_detailMaterialMask','_detailHeightMask','_tintColor'] for s in 'RGB']+['_dyeingGlobalOpacity']
r=Reader(*g[:3]);table=0x2bbfd92+7+0x42a8967
tokens=struct.unpack('<31I',r.read(g[1]+table,124));r.close();lookup=dict(zip(tokens,names));out=[]
for model in prior['attachments']:
 if 'component' not in model:continue
 r=Reader(*g[:3])
 try:
  comp=int(model['component']['address'],16);assert r.ptr(comp)==g[1]+0x5a33e40
  assert r.ptr(r.ptr(int(model['address'],16)+0x28)+8)-0x28==comp
  rp=r.ptr(comp+0xb8);ptr,count=struct.unpack('<QI',r.read(rp+0x40,12));assert 0<count<=8
  for i in range(count):
   r.close();r=Reader(*g[:3]);mi=r.ptr(ptr+i*8);res=r.ptr(mi+0x18)-0x28
   row=dict(model=model['name'],index=i,resource=hex(res),layers=[]);seen=set()
   for depth in range(4):
    if res in seen:break
    seen.add(res);raw=r.read(res,0x148);a,n=struct.unpack_from('<QI',raw,0x78)
    if n>128:
     row['unexpected_resource_header']=raw.hex();break
    layer=dict(address=hex(res),raw=raw.hex(),parameters=[])
    parent=struct.unpack_from('<Q',raw,0x10)[0]
    if parent:
     try:
      sw=r.ptr(parent+0x28);name=r.read(sw+0x18,128).split(b'\0',1)[0].decode('ascii')
      if name.startswith('cd_'):layer['submesh']=name
     except (OSError,ValueError,UnicodeDecodeError):pass
    for j in range(n):
     addr=r.ptr(a+j*8);b=r.read(addr,0x38);token=struct.unpack_from('<I',b,0x28)[0]
     item=dict(address=hex(addr),token=token,name=lookup.get(token),raw=b.hex(),value=b[0x30:0x38].hex())
     if depth==0 and item['name'] and item['name'].startswith('_detail'):
      texture=struct.unpack_from('<Q',b,0x30)[0]
      item['texture_header']=r.read(texture,0x90).hex()
      tb=bytes.fromhex(item['texture_header']);tp,tl=struct.unpack_from('<QI',tb)
      assert 0<tl<256
      item['texture_path']=r.read(tp,tl).decode('ascii')
     layer['parameters'].append(item)
    row['layers'].append(layer)
    weak=struct.unpack_from('<Q',raw,0x98)[0]
    if not weak:break
    p=r.ptr(weak+8)
    if not p:break
    res=p-0x28
   out.append(row)
 finally:r.close()
(ROOT/'research/resolved-parameters.json').write_text(json.dumps(dict(tokens=dict(zip(names,tokens)),materials=out),indent=2))
for row in out:print(row['model'],row['index'],[l.get('submesh') for l in row['layers']])
