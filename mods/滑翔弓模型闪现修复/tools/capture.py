"""Read-only external sampler. No injection, hooks, game calls or input."""
import sys, json, time, struct, hashlib, argparse
from pathlib import Path
from datetime import datetime, timezone
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / '冥想功能/tools'))
from probe_running_game import Reader, find_game

def capture(r, b):
    p = r.ptr
    def u(a): return struct.unpack('<I', r.read(a,4))[0]
    def weak(a):
        sub=p(a+8)
        if r.read(sub+0x15,1)!=b'\0': raise ValueError('expired reference')
        return sub-0x28
    pool=p(b+0x6b52e30); limit=u(pool+0x54); names=p(pool+0x58)
    if not 0<limit<0x30000: raise ValueError('name pool')
    def name(k):
        if k>=limit: return '?'
        row=r.read(names+k*16,16); addr,_,n=struct.unpack_from('<QIH',row)
        if not 0<n<240: return '?'
        return r.read(addr,n).decode('ascii',errors='replace')
    user=p(p(p(b+0x6c2d9f0)+0x30)+0x58); actor=p(user+0xd8)
    if p(actor)!=b+0x54778f8: raise ValueError('unsupported player')
    table=p(actor+0x68); control=p(table+0x40)
    if p(control+8)!=actor: raise ValueError('owner')
    state=weak(p(p(control+0x130)))
    if p(state)!=b+0x5a28090: raise ValueError('state identity')
    mapping=p(state+0xa0); rows=p(mapping+0x58); count=u(mapping+0x60)
    if not 0<count<=64: raise ValueError('model count')
    models=[]
    for i in range(count):
        key,_,record=struct.unpack('<IIQ',r.read(rows+i*16,16))
        model={'part':name(key),'record':hex(record)}
        try:
            comp=weak(p(record+0x28)); entity=weak(p(comp+0x60))
            if p(comp)!=b+0x5a33e40 or p(entity)!=b+0x546f4c0: raise ValueError('model identity')
            socket,pivot=struct.unpack('<II',r.read(entity+0x258,8))
            model.update(component=hex(comp),entity=hex(entity),template=hex(p(record+0x30)),
                alternate=hex(p(record+0x78)),enabled=r.read(comp+0x58,1)[0],
                opacity=struct.unpack('<f',r.read(comp+0xf4,4))[0],socket=name(socket),pivot=name(pivot))
        except (ValueError,OSError) as e: model['unavailable']=str(e)
        models.append(model)
    equipment=[]
    try:
        equip=p(table+0x38); catalog=p(equip+0x90); items=p(catalog+8); n=u(catalog+0x10)
        if p(equip+8)!=actor or n>64: raise ValueError('equipment identity/count')
        for i in range(n):
            raw=r.read(items+i*0xd0,0xd0)
            equipment.append([int.from_bytes(raw[o:o+2],'little') for o in (8,0x90,0xc8)])
    except (ValueError,OSError) as e: equipment={'unavailable':str(e)}
    actions=[]
    try:
        action=p(control+0xe8); holder=p(action+0x88)
        for channel in (0,1):
            slot=p(holder+0x88+channel*8); node,chart,ctx=struct.unpack('<3Q',r.read(slot,24))
            text=r.read(p(p(chart+0x18)),240).split(b'\0',1)[0].decode('ascii')
            actions.append({'chart':text,'context_key_candidate':u(ctx+0x3c)})
    except (ValueError,OSError,UnicodeError) as e: actions.append({'unavailable':str(e)})
    stable=p(user+0xd8)==actor and p(mapping+0x58)==rows and u(mapping+0x60)==count
    return {'actor':hex(actor),'stable_links':stable,'models':models,'equipment_keys_unverified':equipment,'actions':actions}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seconds',type=int,default=180); args=ap.parse_args()
    if not 1<=args.seconds<=300: raise SystemExit('duration 1..300')
    game=find_game()
    if not game: raise SystemExit('game not running')
    if hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e': raise SystemExit('unsupported EXE')
    folder=ROOT/'research'; folder.mkdir(exist_ok=True)
    path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.jsonl')
    r=Reader(*game[:3]); start=time.monotonic(); samples=errors=0
    try:
        r.bytes_read=0; initial=capture(r,game[1])
        with path.open('x',encoding='utf8') as f:
            f.write(json.dumps({'kind':'header','utc':datetime.now(timezone.utc).isoformat(),'pid':game[0],'access':'PROCESS_VM_READ only','interval_target_ms':16,'initial':initial})+'\n'); f.flush()
            print('READY '+str(path)+' models='+str(len(initial['models']))+' actions='+json.dumps(initial['actions']),flush=True)
            while time.monotonic()-start<args.seconds:
                tick=time.monotonic(); row={'t':round(tick-start,4)}; r.bytes_read=0
                try: row.update(capture(r,game[1]))
                except (ValueError,OSError,UnicodeError,struct.error) as e: row['error']=str(e); errors+=1
                f.write(json.dumps(row,ensure_ascii=False)+'\n'); f.flush(); samples+=1
                time.sleep(max(0,0.016-(time.monotonic()-tick)))
            f.write(json.dumps({'kind':'end','samples':samples,'errors':errors})+'\n')
    finally: r.close()
    print(json.dumps({'path':str(path),'samples':samples,'errors':errors}),flush=True)
if __name__=='__main__': main()
