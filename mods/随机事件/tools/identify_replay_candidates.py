"""Locate screenshot labels in original tables; never write game state."""
from pathlib import Path
import bisect,hashlib,json,struct
MOD=Path(__file__).resolve().parents[1]
def main():
    root=MOD/'research/replay'; p=root/'assets'
    body=(p/'missioninfo.staticinfobody').read_bytes(); h=(p/'missioninfo.staticinfoheader').read_bytes()
    count=struct.unpack_from('<H',h)[0]; assert len(h)==2+8*count
    index=list(struct.iter_unpack('<II',h[2:])); offsets=[x[1] for x in index]
    assert offsets==sorted(set(offsets))
    scope=json.loads((MOD/'scope.json').read_text(encoding='utf8'))['groups']
    out=[]
    for title,textkey,parent in [('正在等待的男人','197171687882490113',1000592),('古代矿山','6934983147666800897',1000952)]:
        needle=textkey.encode(); assert body.count(needle)==1
        pos=body.index(needle); i=bisect.bisect_right(offsets,pos)-1
        key,start=index[i];end=offsets[i+1] if i+1<count else len(body);r=body[start:end]
        assert struct.unpack_from('<I',r)[0]==key
        n=struct.unpack_from('<I',r,4)[0]; assert n<256
        name=r[8:8+n].decode('utf8'); blocked=r[8+n]; actual=struct.unpack_from('<I',r,9+n)[0]
        assert actual==parent and blocked==0
        group=next(g for g in scope if g['key']==parent); assert key in group['missions']
        assert r[pos-start-4:pos-start]==struct.pack('<I',len(needle))
        out.append(dict(title=title,text_key=textkey,mission_key=key,parent_quest=parent,parent_title=group['title'],name=name,offset=start,size=len(r),record_sha256=hashlib.sha256(r).hexdigest(),status='table identity; runtime completion and reset semantics not established'))
    (root/'REPLAY-CANDIDATES.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(out,ensure_ascii=True))
if __name__=='__main__':main()
