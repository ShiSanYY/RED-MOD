"""Bounded read-only live inventory. No injection, calls, keys, or writes."""
from audit_2949 import *
import ctypes as c,struct
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game,Reader,snapshot,ModuleEntry,K

def main():
    assert sha(NEW.read_bytes())==NEW_HASH
    game=find_game();assert game,'Game unavailable'
    pid,base,size,path=game;assert Path(path).resolve()==NEW.resolve()
    report={'pid':pid,'game_sha256':NEW_HASH,'base':hex(base),'access':'PROCESS_VM_READ only','game_writes':False,'modules':[]}
    h=snapshot(0x18,pid);e=ModuleEntry();e.size=c.sizeof(e)
    try:
        ok=K.Module32FirstW(h,c.byref(e))
        while ok:
            if e.name.lower().endswith('.asi'):
                p=Path(e.path);report['modules'].append({'name':e.name,'sha256':sha(p.read_bytes()),'base':hex(e.base),'path':str(p)})
            ok=K.Module32NextW(h,c.byref(e))
    finally:K.CloseHandle(h)
    m=Reader(pid,base,size)
    try:
        d=json.loads((OUT/'data-map.json').read_text('utf8'))
        worldrva=int(d['0x6d691b0']['candidates'][0],16)
        world=m.ptr(base+worldrva);manager=m.ptr(world+0x30);user=m.ptr(manager+0x58);actor=m.ptr(user+0xd8)
        report.update(world=hex(world),user_type=m.rtti(user),actor=hex(actor),actor_type=m.rtti(actor),components=[])
        table=m.ptr(actor+0x68)
        for slot,p in enumerate(struct.unpack('<64Q',m.read(table,512))):
            if p<0x10000:continue
            try:report['components'].append({'offset':hex(slot*8),'address':hex(p),'owner_matches':m.ptr(p+8)==actor,'rtti':m.rtti(p)})
            except (ValueError,OSError,UnicodeError):pass
        report['actor_stable']=m.ptr(user+0xd8)==actor
    except (ValueError,OSError,UnicodeError) as exc:report['error']=str(exc)
    finally:report['bytes_read']=m.bytes_read;m.close()
    save(OUT/f'LIVE-{pid}.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
