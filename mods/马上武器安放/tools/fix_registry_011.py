from pathlib import Path
m=Path('mods/马上武器安放')
for rel in ['tools/build.py','tools/package.py','tools/validate_live.py','tools/replay_live.py','src/runtime.cpp']:
 p=m/rel;s=p.read_text('utf8').replace('0.1.0','0.1.1');p.write_text(s,encoding='utf8')
p=m/'src/mount_memory.hpp';s=p.read_text();s=s.replace('Address hs{},hr{};', 'Address hs{},hr{};')
a='''||!capacity||capacity>100000|| (parent&0xfffffu)>=capacity||!ptr(array+(parent&0xfffffu)*8,s.horse)
           ||!type(s.horse,0x54778f8)||!read(s.horse+0x60,horse_id)||horse_id!=parent
           ||!ptr(s.horse+0x68,horse_table)'''
b='''||!capacity||capacity>4096)return false;
        // This is an object array, not an ID-indexed table. Slot order changes on reload.
        Address horse_slot{};
        for(unsigned i=0;i<capacity;++i){Address candidate{};std::uint32_t id{};
            if(!read(array+i*8,candidate))return false;
            if(candidate<0x10000||candidate>=0x800000000000ULL||!type(candidate,0x54778f8)
               ||!read(candidate+0x60,id)||id!=parent)continue;
            s.horse=candidate;horse_slot=array+i*8;break;
        }
        if(!s.horse||!ptr(s.horse+0x68,horse_table)'''
assert a in s;s=s.replace(a,b).replace('if(!is(user+0xd8,s.player)||','if(!is(horse_slot,s.horse)||!read(s.horse+0x60,horse_id)||horse_id!=parent||!is(user+0xd8,s.player)||');p.write_text(s)
for rel in ['src/native_api.hpp','tests/reader_host.cpp']:
 p=m/rel;p.write_text(p.read_text().replace('used+n>32768','used+n>131072'))
p=m/'tests/memory_tests.cpp';s=p.read_text().replace('m.put(manager+0x134,4000u)','m.put(manager+0x134,4u)');s=s.replace('Fixture drawn;', '''// Reproduce the failed live session: ID low bits=2, horse actually at slot 3.
    Fixture reordered;auto wrong=reordered.m.alloc();reordered.m.put(wrong,base+0x54778f8);reordered.m.put(wrong+0x60,0xb0100004u);
    reordered.m.put(reordered.array+16,wrong);reordered.m.put(reordered.array+24,reordered.horse);
    assert(reordered.read(s)&&s.horse==reordered.horse);
    Fixture drawn;''');p.write_text(s)
