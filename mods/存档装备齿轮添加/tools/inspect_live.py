"""2944 bounded read-only equipment survey. Never writes to the game."""
from pathlib import Path
import sys, struct, json, hashlib
from datetime import datetime, timezone
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
sys.path.insert(0, str(PROJECT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader, find_game, inspect_actor

def main():
    g = find_game()
    if not g: raise RuntimeError('Game not running')
    pid, base, size, exe = g
    digest = hashlib.sha256(Path(exe).read_bytes()).hexdigest()
    if digest != '6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7':
        raise RuntimeError('Unsupported game hash')
    r = Reader(pid, base, size)
    report = dict(pid=pid, base=hex(base), sha256=digest, read_only=True)
    try:
        world=r.ptr(base+0x6d691b0); manager=r.ptr(world+0x30)
        user=r.ptr(manager+0x58); actor=r.ptr(user+0xd8)
        report['actor']=hex(actor)
        report['character']=inspect_actor(r,user,actor)
        table=r.ptr(actor+0x68)
        report['equipment_candidates']=[]
        for c in report['character']['components']:
            if 'Equip' not in c['rtti']['type']: continue
            at=int(c['address'],16)
            entry=dict(component=c, raw=r.read(at,256).hex(), tables=[])
            for off in (0x58,0x80,0x88,0x90):
                try:
                    desc=r.ptr(at+off)
                    entry['tables'].append(dict(offset=hex(off),address=hex(desc),raw=r.read(desc,96).hex()))
                except (ValueError,OSError): pass
            report['equipment_candidates'].append(entry)
            desc=r.ptr(at+0x90)
            data=r.ptr(desc+8)
            n=struct.unpack('<I',r.read(desc+0x10,4))[0]
            if not 0<n<=64: raise ValueError('Unexpected equip count')
            items=[]
            definitions=r.ptr(r.ptr(base+0x6d69ac8)+0x58)
            for i in range(n):
                raw=r.read(data+i*0xd0,0xd0)
                row=struct.unpack_from('<H',raw,8)[0]
                if row==65535: continue
                item=dict(slot=i,tag=struct.unpack_from('<H',raw,0xc8)[0],address=hex(data+i*0xd0),raw=raw.hex(),row=row)
                try:
                    definition=r.ptr(definitions+row*8)
                    item['key']=r.read(r.ptr(r.ptr(definition+8)),128).split(b'\0')[0].decode('ascii')
                    item['vectors']=[]
                    for offset in (0x50,0x58,0x60):
                        ptr,count,cap=struct.unpack_from('<QII',raw,offset)
                        if ptr>=0x10000 and 0<count<=5 and count<=cap<=5:
                            item['vectors'].append(dict(offset=hex(offset),address=hex(ptr),count=count,capacity=cap,raw=r.read(ptr,count*6).hex()))
                except (ValueError,OSError,UnicodeError) as exc: item['error']=str(exc)
                items.append(item)
            entry['items']=items
    finally: r.close()
    out=ROOT/'research';out.mkdir(parents=True,exist_ok=True)
    p=out/f'inspect-{pid}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json'
    p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(p)
    for c in report['equipment_candidates']:
        for item in c['items']:
            print(item['tag'],item.get('key'),bytes.fromhex(item['raw'])[0x70],item.get('vectors'))
if __name__=='__main__': main()
