"""Independent saved native-witch transition and exact-build serializer checks."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=[('targets-30476-20260919T144057Z.json','49779dff39e974ff2460a4f85a931552178615ee356ec78202915caf2a96e583'),
       ('targets-30476-20260919T144300Z.json','d7ef9b09da17918b6124af4cfdea6e997a8be7465c95bc3af3abc45da3bf7f05')]
def check():
    samples=[]
    for name,digest in FILES:
        data=(ROOT/'research'/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Native witch evidence changed')
        samples.append(json.loads(data))
    for realm in ('client','server'):
        before,after=[next(i for i in s[realm]['items'] if i['tag']==4) for s in samples]
        if before['key']!='Mercenary_Leather_Armor' or before['row']!=5433 or before['instance']!=after['instance']:raise ValueError('Wrong native sample')
        if before['address']!=after['address'] or before['sockets']!=after['sockets']:raise ValueError('Native sample object changed')
        a,b=bytes.fromhex(before['raw']),bytes.fromhex(after['raw'])
        if len(a)!=0xd0 or len(b)!=0xd0:raise ValueError('Invalid native sample length')
        if [(i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]!=[(0x70,0,2)]:raise ValueError('Unexpected native witch transition')
    return {'native_witch_0_to_2':True,'source_files':FILES,'save_conversion_rva':'0x188ccb0','count_copy_rva':'0x188cfd1','save_reload_verified':False}
if __name__=='__main__':print(json.dumps(check(),indent=2))
