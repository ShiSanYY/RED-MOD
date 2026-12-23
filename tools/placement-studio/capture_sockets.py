from capture_scene import *
g=find_game();r=Reader(*g[:3]);out=[]
try:
 for mod in ('马上武器安放','冥想功能'):
  p=ROOT/'mods'/mod/'preview-calibrated/assets/capture.json';snap=json.loads(p.read_text('utf8'));assert snap['pid']==g[0]
  for a in snap['equipment']['attachments']:
   if 'Sword' not in a['name']:continue
   r.bytes_read=0;e=int(a['scene']['entity'],16);assert r.read(e+0x200,8).hex()==a['scene']['scene_id']
   key=a['scene']['socket_keys'][1];cache=r.ptr(e+0x110);tables,n=struct.unpack('<QI',r.read(cache+0x20,12));assert n<=64
   for ti in range(n):
    r.bytes_read=0;t=r.ptr(tables+8*ti);rows,count=struct.unpack('<QI',r.read(t,12));assert count<=512
    for i in range(count):
     r.bytes_read=0;c,desc=struct.unpack('<2Q',r.read(rows+16*i,16))
     if int.from_bytes(r.read(desc+0x28,4),'little')!=key:continue
     v=r.ptr(desc);row={'mod':mod,'name':a['name'],'key':key,'socket':a['scene']['sockets'][1],'descriptor':hex(desc),'vtable':hex(v-r.base),'getter':hex(r.ptr(v+0x2c0)-r.base),'raw':r.read(desc,256).hex(),'component':hex(c)}
     socket_state=r.ptr(c+0xb0);index=int.from_bytes(r.read(desc+0x5c,4),'little');assert index<512
     row['index']=index;row['cached']=struct.unpack('<10f',r.read(r.ptr(socket_state+0x50)+index*40,40));row['descriptor_transform']=struct.unpack_from('<10f',bytes.fromhex(row['raw']),0x2c)
     out.append(row);print(json.dumps({k:v for k,v in row.items() if k!='raw'},ensure_ascii=False))
finally:r.close()
(ROOT/'tools/placement-studio/sockets.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
