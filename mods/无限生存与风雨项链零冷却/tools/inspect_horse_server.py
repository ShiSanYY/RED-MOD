"""Bounded read-only server registry, current hook and module-state evidence."""
from probe_horse_stamina import *
from prepare_horse_stamina import save
import pefile, capstone, zipfile

def main():
    game=find_game();require(game,'game not running')
    require(hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()==EXPECTED,'game hash')
    m=Reader(*game[:3]);report={'pid':game[0],'read_only':True,'game_sha256':EXPECTED}
    try:
        current=capture(m);report['client']=current
        require('horse_id' in current,'not mounted')
        wanted=int(current['horse_id'],16)
        m.bytes_read=0
        service=m.ptr(m.base+0x6d69520);manager=m.ptr(service+8)
        count=u32(m,manager+0x98);require(0<count<=65536,'server buckets')
        buckets=m.ptr(manager+0xa8);values=m.ptr(manager+0xb0)
        report['server_registry']={'service':hex(service),'manager':hex(manager),
            'type':m.rtti(manager),'count':count,'buckets':hex(buckets),'values':hex(values)}
        matches=[];seen=set();total=0
        for b in range(count):
            total+=m.bytes_read;m.bytes_read=0
            require(total<8*1024*1024,'server survey read budget')
            node=buckets+b*0x100;n=u32(m,node);require(n<=30,'bucket capacity')
            for i in range(n):
                index=u32(m,node+12+i*8);require(index<=1048576,'actor value index')
                holder=m.ptr(values+index*8);actor=m.ptr(holder+8)
                if actor in seen:continue
                seen.add(actor)
                try:
                    if u32(m,actor+0x60)!=wanted:continue
                    kind=m.rtti(actor)
                    if kind['type']!='.?AVServerChildOnlyInGameActor@pa@@':continue
                    matches.append({'actor':hex(actor),'id':hex(wanted),'type':kind,
                        'bucket':b,'value_index':index,'holder':hex(holder),'resources':resources(m,actor)})
                except OSError:continue
        require(len(matches)==1,'server horse identity not unique')
        report['server_horse']=matches[0];report['server_scan_bytes']=total+m.bytes_read
        m.bytes_read=0
        require(capture(m)['horse_id']==current['horse_id'],'mount changed')
        report['modules']=module_inventory(game[0]);m.bytes_read=0
        md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
        for module in report['modules']:
            module['states']={}
            if module['name']=='CrimsonRoute.asi':continue
            pe=pefile.PE(module['path']);base=module['base']
            for sym in getattr(pe,'DIRECTORY_ENTRY_EXPORT',type('Empty',(),{'symbols':[]})).symbols:
                name=sym.name.decode() if sym.name else ''
                if not any(x in name for x in ['InitializationResult','State','Status','Active','Flags','Changes','Calls','HorseStamina']):continue
                ins=list(md.disasm(pe.get_data(sym.address,16),base+sym.address))
                # Read only simple single-atomic getters. Never execute exports.
                loads=[];valid=False
                for instruction in ins:
                    if instruction.mnemonic=='ret':valid=True;break
                    if instruction.mnemonic not in ('push','pop','mov','movzx'):break
                    for op in instruction.operands:
                        if op.type==capstone.x86.X86_OP_MEM and op.mem.base==capstone.x86.X86_REG_RIP:
                            loads.append((instruction.address+instruction.size+op.mem.disp,op.size))
                if valid and len(loads)==1:module['states'][name]=int.from_bytes(m.read(*loads[0]),'little')
        hooks=json.loads((ROOT/'research/update-2944/HOOK-RANGES.json').read_text('utf8'))['hooks']
        report['hooks']=[{**h,'live_prefix':m.read(game[1]+int(h['rva'],16),16).hex()} for h in hooks]
        packages={}
        for path in (ROOT/'mods').glob('*/dist/*.zip'):
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    if name.endswith('.asi'):packages[Path(name).name]=hashlib.sha256(z.read(name)).hexdigest()
        for module in report['modules']:module['matches_delivery']=packages.get(module['name'])==module['sha256']
        report['limitations']='Module enumeration is not guaranteed loading order. Third-party CrimsonRoute internals unverified.'
    finally:m.close()
    save(OUT/f'SERVER-AND-MODULES-{game[0]}.json',report)
    print(json.dumps({'server_horse':{k:v for k,v in report['server_horse'].items() if k!='resources'},'states':{x['name']:x['states'] for x in report['modules']},
        'delivery_matches':{x['name']:x['matches_delivery'] for x in report['modules']}},ensure_ascii=False))

if __name__=='__main__':main()
