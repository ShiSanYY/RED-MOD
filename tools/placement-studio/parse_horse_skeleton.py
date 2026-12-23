from export_models import *
p=ROOT/'mods/马上武器安放/research/placement-studio/source/horse-skeleton-decoded.bin'
b=p.read_bytes();assert b[:16]==b'PAR \x01\x05'+bytes(range(10))
count=struct.unpack_from('<H',b,20)[0];assert 0<count<=512
at=22;rows=[]
for i in range(count):
    key,length=struct.unpack_from('<IB',b,at);at+=5
    name=b[at:at+length].decode('ascii');at+=length
    parent=struct.unpack_from('<i',b,at)[0];at+=4
    matrices=np.frombuffer(b,dtype='<f4',count=64,offset=at).reshape(4,4,4).copy();at+=256
    transform=struct.unpack_from('<10f',b,at);at+=40
    assert -1<=parent<i and np.isfinite(matrices).all()
    assert np.max(np.abs(matrices[0]@matrices[1]-np.eye(4)))<.001,(i,name)
    rows.append({'name':name,'hash':key,'index':i,'parent':parent,'inverseBind':matrices[1].flatten().tolist(),'bind':matrices[0].flatten().tolist()})
assert rows[46]['name']=='Bip01 Spine3'
o=p.parent/'horse-skeleton.json';o.write_text(json.dumps(rows,indent=2),encoding='utf8')
print('Validated',count,'bones, inverse binds, parent ordering, Spine3 index 46; tail bytes',len(b)-at)
