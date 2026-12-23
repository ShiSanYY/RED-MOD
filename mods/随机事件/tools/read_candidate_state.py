"""Read-only two-key lookup using native 5ca91b/5cbb90 bucket evidence."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,struct,sys
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
def lookup(r,m,key):
    h=r.read(m,32);buckets,used=struct.unpack_from('<II',h);table,items=struct.unpack_from('<QQ',h,16)
    assert 0<buckets<=100000 and used<=100000 and table>65536 and items>65536
    bucket=table+(key%buckets)*256;b=r.read(bucket,256);n=struct.unpack_from('<I',b)[0];assert n<=31
    result={'map':hex(m),'buckets':buckets,'count':used,'key':key,'found':False}
    for i in range(n):
        k,idx=struct.unpack_from('<II',b,8+i*8)
        if k!=key:continue
        assert idx<100000
        item=r.ptr(items+idx*8);data=r.read(item,224);assert struct.unpack_from('<I',data,4)[0]==key
        result.update(found=True,item=hex(item),bytes=data.hex(),value_rtti=r.rtti(item+8))
        if result['value_rtti']['type']=='.?AVMissionStateData@pa@@':
            # Independent reflection: 192cb39 -> 847540 getter (+2c),
            # 192ee5a declares _completeCount offset 7c.
            result['state_raw']=data[8+0x2c]
            result['complete_count']=struct.unpack_from('<I',data,8+0x7c)[0]
        elif result['value_rtti']['type']=='.?AVStageStateData@pa@@':
            result['native_status_raw']=data[8+0x88] # 1ac1d30 return field; enum not assumed.
        break
    return result
def main():
    game=find_game();assert game
    pid,base,size,path=game
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()=='a9e5ca2076367e7995b81a3a4803f7259ab7dac3415df8ea949043ef635a174a'
    d=json.loads((ROOT/'research/update-2949/data-map.json').read_text());w=int(d['0x6d691b0']['candidates'][0],16)
    r=Reader(pid,base,size)
    try:
        user=r.ptr(r.ptr(r.ptr(base+w)+0x30)+0x58);actor=r.ptr(user+0xd8);assert actor>65536
        comp=r.ptr(r.ptr(actor+0x68)+0x138);assert r.rtti(comp)['type']=='.?AVClientSelfQuestActorComponent@pa@@' and r.ptr(comp+8)==actor
        manager=r.ptr(comp+0x18);assert r.rtti(manager)['type']=='.?AVClientQuestManager@pa@@'
        rows=[dict(lookup(r,manager+off,key),map_offset=hex(off)) for off in (0x68,0x1c0) for key in (1000227,1001636)]
        assets=MOD/'research/replay/assets'
        body=(assets/'missioninfo.staticinfobody').read_bytes();header=(assets/'missioninfo.staticinfoheader').read_bytes()
        assert len(header)==2+8*struct.unpack_from('<H',header)[0]
        index=dict(struct.iter_unpack('<II',header[2:]))
        for key in (1000227,1001636):
            at=index[key];n=struct.unpack_from('<I',body,at+4)[0];assert n<256
            pos=at+13+n;count=struct.unpack_from('<I',body,pos)[0];assert count<=32
            for child in struct.unpack_from('<'+'I'*count,body,pos+4):
                assert child in index
                rows.append(dict(lookup(r,manager+0x68,child),map_offset='0x68',parent_candidate=key))
        for key in (1002320,1018725):
            rows.append(dict(lookup(r,manager+0x88,key),map_offset='0x88',candidate_stage=True))
        enum_sample={}
        try:
            # Parallel arrays built by native 19f02d0; no invocation.
            names,nc,_=struct.unpack('<QII',r.read(base+0x6f31d88,16))
            values,vc,_=struct.unpack('<QII',r.read(base+0x6f31d98,16))
            assert 0<nc==vc<=32
            entries=[]
            for i in range(nc):
                raw=r.read(r.ptr(names+i*8),24);ptr,length=struct.unpack_from('<QI',raw);assert 0<length<=64
                entries.append({'value':struct.unpack('<I',r.read(values+i*4,4))[0],'name':r.read(ptr,length).decode('utf8'),'string_header':raw.hex()})
            enum_sample={'entries':entries,'native_evidence':'CODE-19f02d0.txt'}
            names_by_value={e['value']:e['name'] for e in entries}
            for row in rows:
                if 'state_raw' in row:row['state_name']=names_by_value.get(row['state_raw'])
        except (ValueError,OSError,AssertionError) as exc:enum_sample={'unavailable':str(exc)}
        assert r.ptr(user+0xd8)==actor and r.ptr(comp+0x18)==manager
        out=dict(pid=pid,actor=hex(actor),manager=hex(manager),access='PROCESS_VM_READ',writes=False,native_evidence=['CODE-5ca840.txt','CODE-5cbb10.txt','CODE-1aca110.txt','CODE-192c8a0.txt','CODE-847540.txt','CODE-192ebd0.txt'],rows=rows,limitation='State offset and complete-count offset confirmed from native reflection; enum meaning and reset semantics not established.')
        out['enum_sample']=enum_sample
        if 'entries' in enum_sample:
            out['limitation']='Mission enum and selected native fields confirmed; stage status enum, complete stage dependency graph and reset semantics remain unverified.'
    finally:r.close()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out['observed_utc']=stamp
    history=MOD/'research/replay/live-history';history.mkdir(exist_ok=True)
    payload=json.dumps(out,indent=2)+'\n'
    (history/(stamp+'.json')).write_text(payload,encoding='utf8')
    (MOD/'research/replay/LIVE-CANDIDATE-STATE.json').write_text(payload,encoding='utf8')
    print(json.dumps({'pid':pid,'observed_utc':stamp,'rows':[{k:v for k,v in row.items() if k not in ('bytes','map','item','value_rtti')} for row in rows],'enum_sample':enum_sample,'snapshot':str(history/(stamp+'.json'))}))
if __name__=='__main__':main()
