"""Only PROCESS_VM_READ; verify pinned native preflights before delivery."""
from live_2949 import *

def main():
    assert sha(NEW.read_bytes())==NEW_HASH
    g=find_game();assert g;pid,base,size,path=g;m=Reader(pid,base,size)
    report={'pid':pid,'game_sha256':NEW_HASH,'read_only':True,'game_writes':False,'checks':[]}
    try:
        guards=[]
        for mod in SPECS:
            for file in json.loads((ROOT/'mods'/mod/'research/update-2949/PREPARED.json').read_text('utf8'))['files']:
                for guard in file['guards']:
                    for r in guard['new_rvas']:guards.append((mod,r,guard['new_bytes']))
        guards += [(r['mod'],r['rva'],r['bytes']) for r in json.loads((OUT/'GUARD-CHECKS.json').read_text('utf8'))['checks']]
        seen=set()
        for mod,r,h in guards:
            if (mod,r,h) in seen:continue
            seen.add((mod,r,h));expected=bytes.fromhex(h);actual=m.read(base+int(r,16),len(expected))
            report['checks'].append({'mod':mod,'rva':r,'length':len(expected),'pass':actual==expected,'actual':actual.hex() if actual!=expected else None})
        constant_rva=0xc7443b5+6-0x1bca542
        raw=struct.unpack('<I',m.read(base+constant_rva,4))[0]
        report['resource_commit_constant']={'rva':hex(constant_rva),'raw':hex(raw),'decoded':hex((raw-0xcf294ce8)&0xffffffff),'pass':(raw-0xcf294ce8)&0xffffffff==0x18}
        registry=m.ptr(base+0x6d6e410);count=struct.unpack('<I',m.read(registry+8,4))[0]
        world=m.ptr(base+0x6d691b0);region=m.ptr(m.ptr(world+0xc8));key=struct.unpack('<H',m.read(region+0x2b2,2))[0]
        entry=m.ptr(m.ptr(registry+0x58)+key*8) if key<65535 else 0
        report['clock_registry']={'count':count,'region_key':key,'override':m.read(entry+0x69,1)[0] if entry else None,'region_type':m.rtti(region),'pass':0<count<=65536 and (key==65535 or key<count)}
        report['all_code_original']=all(r['pass'] for r in report['checks'])
    finally:report['bytes_read']=m.bytes_read;m.close()
    save(OUT/'LIVE-GATES.json',report)
    print('native byte checks',len(report['checks']),'failed',[r for r in report['checks'] if not r['pass']])
    print('commit constant',report['resource_commit_constant'],'clock',report['clock_registry'])

if __name__=='__main__':main()
