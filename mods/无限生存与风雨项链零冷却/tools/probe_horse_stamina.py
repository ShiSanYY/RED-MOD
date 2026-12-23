"""2944 horse survey: PROCESS_VM_READ only, no injection, calls, input or writes.

Resource layout is a candidate until paired standing/running observations and
native evidence agree. Every capture is retained; unavailable is not success.
"""
from pathlib import Path
import argparse, ctypes, hashlib, json, struct, sys, time
from datetime import datetime, timezone
sys.dont_write_bytecode = True
from memory_readonly import Reader, find_game
from prepare_horse_stamina import MOD, ROOT, OUT, GAME, EXPECTED

def u32(m, p): return struct.unpack('<I',m.read(p,4))[0]
def require(value, message):
    if not value: raise ValueError(message)

def resources(m, actor):
    table=m.ptr(actor+0x68);status=m.ptr(table+0x20)
    kind=m.rtti(status);root=m.ptr(status+0x18)
    require(m.ptr(status+8)==actor and m.ptr(root)==status,'resource reciprocal links')
    entries=m.ptr(root+0x58);count=u32(m,root+0x60)
    require(1<=count<=64,'resource count')
    rows=[]
    for i in range(count):
        p=entries+i*0x90;data=m.read(p,0x90)
        rows.append({'index':i,'address':hex(p),'type':struct.unpack_from('<i',data)[0],
            'current':struct.unpack_from('<q',data,8)[0],
            'maximum':struct.unpack_from('<q',data,0x18)[0],
            'extra':struct.unpack_from('<q',data,0x20)[0],
            'minimum':struct.unpack_from('<q',data,0x28)[0],'raw':data.hex()})
    require(m.ptr(actor+0x68)==table and m.ptr(table+0x20)==status and m.ptr(status+8)==actor
        and m.ptr(status+0x18)==root and m.ptr(root)==status and m.ptr(root+0x58)==entries
        and u32(m,root+0x60)==count,'resource identity changed')
    return {'status_type':kind,'status':hex(status),'root':hex(root),'entries':hex(entries),'rows':rows}

def capture(m):
    world=m.ptr(m.base+0x6d691b0);manager=m.ptr(world+0x30)
    require(m.ptr(manager)==m.base+0x55b5f18,'manager type')
    user=m.ptr(manager+0x58);require(m.ptr(user)==m.base+0x55b5958,'user type')
    player=m.ptr(user+0xd8);require(m.ptr(player)==m.base+0x5585770,'player type')
    player_id=u32(m,player+0x60);table=m.ptr(player+0x68)
    hierarchy=m.ptr(table+55*8)
    require(m.ptr(hierarchy)==m.base+0x5578b88 and m.ptr(hierarchy+8)==player,'hierarchy type/owner')
    parent=u32(m,hierarchy+0x1c)
    out={'player':hex(player),'player_id':hex(player_id),'parent_id':hex(parent),
         'player_resources':resources(m,player),'stable':False}
    if parent&0xf0000000!=0xb0000000:
        out['status']='not_mounted'
        require(m.ptr(user+0xd8)==player and u32(m,hierarchy+0x1c)==parent,'player changed')
        out['stable']=True
        return out
    array=m.ptr(manager+0x128);count=u32(m,manager+0x134)
    require(0<count<=4096,'actor registry count')
    # Chunked registry reads stay within Reader's per-read and total budgets.
    candidates=[]
    for offset in range(0,count,64):
        n=min(64,count-offset)
        for j,p in enumerate(struct.unpack('<'+'Q'*n,m.read(array+offset*8,n*8))):
            if not 0x10000<=p<0x800000000000:continue
            try:
                if m.ptr(p)==m.base+0x5585770 and u32(m,p+0x60)==parent:
                    candidates.append((p,array+(offset+j)*8))
            except OSError:continue
    require(len(candidates)==1,'mount identity not unique')
    horse,slot=candidates[0];ht=m.ptr(horse+0x68);control=m.ptr(ht+0x40)
    require(m.ptr(control)==m.base+0x55b53c8 and m.ptr(control+8)==horse,'horse control type/owner')
    holder=m.ptr(control+0x40);string=m.ptr(holder+0x38);chars=m.ptr(string)
    raw=m.read(chars,160);require(b'\0' in raw,'appearance terminator')
    appearance=raw.split(b'\0')[0].decode('ascii')
    require(appearance.startswith('character/appearance/4_riding/cd_r0002_00_horse/'),'not a verified horse appearance')
    out.update(horse=hex(horse),horse_id=hex(parent),horse_type=m.rtti(horse),appearance=appearance)
    # Survey status type instead of assuming the player's status type applies.
    out['horse_resources']=resources(m,horse)
    require(m.ptr(user+0xd8)==player and u32(m,player+0x60)==player_id
        and m.ptr(player+0x68)==table and m.ptr(table+55*8)==hierarchy
        and u32(m,hierarchy+0x1c)==parent and m.ptr(manager+0x128)==array
        and u32(m,manager+0x134)==count and m.ptr(slot)==horse and u32(m,horse+0x60)==parent
        and m.ptr(horse+0x68)==ht,'mount changed during capture')
    out.update(stable=True,status='candidate_resource_snapshot')
    return out

def module_inventory(pid):
    sys.path.insert(0,str(ROOT/'tools/maintenance'))
    from live_conflict_audit import modules
    result=[]
    for index,row in enumerate(modules(pid)):
        if Path(row['path']).suffix.lower()!='.asi':continue
        result.append({**row,'enumeration_index_not_guaranteed_load_order':index,
            'sha256':hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()})
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--label',default='initial')
    p.add_argument('--seconds',type=int,default=1);a=p.parse_args()
    require(1<=a.seconds<=60,'seconds must be 1..60')
    require(a.label.replace('-','').replace('_','').isalnum(),'invalid label')
    OUT.mkdir(parents=True,exist_ok=True)
    target=OUT/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'-'+a.label+'.jsonl')
    game=find_game()
    with target.open('x',encoding='utf8') as f:
        def emit(row): f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
        if not game:
            emit({'status':'game_not_running','read_only':True})
            print(json.dumps({'status':'game_not_running','output':str(target)},ensure_ascii=False));return
        require(Path(game[3]).resolve()==GAME.resolve(),'game path')
        require(hashlib.sha256(GAME.read_bytes()).hexdigest()==EXPECTED,'game hash')
        emit({'header':True,'pid':game[0],'base':hex(game[1]),'sha256':EXPECTED,
            'access':'PROCESS_VM_READ only','modules':module_inventory(game[0]),
            'label':a.label,'gameplay_verified':False})
        summary={}
        for i in range(a.seconds*5):
            m=Reader(*game[:3])
            try: row=capture(m)
            except (ValueError,OSError,UnicodeError) as e:row={'status':'rejected','error':str(e)}
            finally:m.close()
            row.update(sample=i,monotonic=time.monotonic(),bytes_read=m.bytes_read);emit(row)
            summary[row['status']]=summary.get(row['status'],0)+1
            if i+1<a.seconds*5:time.sleep(.2)
        print(json.dumps({'output':str(target),'samples':summary},ensure_ascii=False))

if __name__=='__main__':main()
