"""Bounded PROCESS_VM_READ-only survey; no native invocation or state writes."""
from pathlib import Path
import hashlib,json,sys
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
def main():
    game=find_game()
    if not game: raise RuntimeError('Game unavailable')
    pid,base,size,path=game
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
    d=json.loads((ROOT/'research/update-2949/data-map.json').read_text());w=int(d['0x6d691b0']['candidates'][0],16)
    r=Reader(pid,base,size);out={'pid':pid,'access':'PROCESS_VM_READ only','game_writes':False,'scope':'component identity only; no task reset validated'}
    try:
        world=r.ptr(base+w);out['world']=hex(world)
        manager=r.ptr(world+0x30);out['manager']=hex(manager)
        user=r.ptr(manager+0x58);out['user']=hex(user)
        actor=r.ptr(user+0xd8);out['actor']=hex(actor)
        if actor<0x10000:raise ValueError('Controlled actor unavailable; return to playable scene before sampling')
        table=r.ptr(actor+0x68);comp=r.ptr(table+0x138)
        out.update(actor=hex(actor),component=hex(comp),rtti=r.rtti(comp))
        assert out['rtti']['type']=='.?AVClientSelfQuestActorComponent@pa@@' and r.ptr(comp+8)==actor
        out['component_prefix']=r.read(comp,512).hex();out['pointers']=[]
        for off in range(0x10,0x200,8):
            try:
                ptr=r.ptr(comp+off)
                if ptr<0x10000:continue
                rt=r.rtti(ptr);out['pointers'].append({'offset':hex(off),'address':hex(ptr),'rtti':rt})
            except (ValueError,OSError,UnicodeError):pass
        out['stable']=r.ptr(r.ptr(actor+0x68)+0x138)==comp
    except (ValueError,OSError,UnicodeError) as exc:
        out['status']='live scene unavailable';out['error']=str(exc)
    finally:r.close()
    (MOD/'research/replay/LIVE-QUEST-SURVEY.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in out.items() if k!='component_prefix'},ensure_ascii=True))
if __name__=='__main__':main()
