from observe import *
pid,base,size,path=find_game();m=Reader(pid,base,size)
def clipname(r):
    if not r:return None
    try:return m.read(m.ptr(m.ptr(r+0x18)),240).split(b'\0',1)[0].decode('ascii')
    except (OSError,ValueError,UnicodeError):return 'unresolved'
def playback():
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8)
    ctrl=m.ptr(m.ptr(actor+0x68)+0x40);state=m.ptr(m.ptr(m.ptr(ctrl+0x130))+8)
    complete=m.ptr(m.ptr(state+0x50)+8)-0x28;player=m.ptr(complete+0x200)
    direct=m.ptr(player+0x1d8);indirect=m.ptr(player+0x1c8);rows=[]
    for ch in (0,1):
        raw=m.read(direct+ch*0x98,0x98);resource=struct.unpack_from('<Q',raw,0x18)[0]
        row={'channel':ch,'direct':raw.hex(),'resource':clipname(resource),'chain':[]};rows.append(row)
        if not indirect:continue
        holder=m.ptr(indirect+ch*0x20+8)
        if not holder:continue
        clock=m.ptr(holder+0x38)
        for depth in range(4):
            if not clock:break
            vt=m.ptr(clock);query=m.ptr(vt+0x38)
            raw=m.read(clock+0x50,0x98);resource=struct.unpack_from('<Q',raw,0x18)[0]
            item={'address':hex(clock),'vt':hex(vt-base),'query':hex(query-base),'raw':raw.hex(),'resource':clipname(resource)}
            if query-base==0x2d9ad90:
                graph=struct.unpack_from('<Q',raw,0x80)[0]
                if graph:
                    item['graph80']={'address':hex(graph),'vtable':hex(m.ptr(graph)-base),'raw':m.read(graph,0x180).hex(),'resources':[]}
                    vector=m.ptr(graph+0x150);count=int.from_bytes(m.read(graph+0x158,4),'little')
                    if count>64:raise ValueError('Graph resource bound')
                    for k in range(count):
                        r=m.ptr(vector+k*8);item['graph80']['resources'].append({'address':hex(r),'path':clipname(r)})
            if query-base==0x2d9ad90:
                src=m.ptr(clock+0x120)
                item['source']=hex(src)
                if src:
                    item['source_raw']=m.read(src,0x60).hex()
                    actual=m.ptr(src+0x28)
                    item['actual_resource']=hex(actual)
                    item['actual_name']=clipname(actual)
            if query-base==0x2d94fc0:
                other=m.ptr(clock+0xa0)
                if other:
                    item['other']=hex(other);item['other_raw']=m.read(other+0x50,0x98).hex()
                    item['other_resource']=clipname(m.ptr(other+0x68))
            row['chain'].append(item)
            prefix=m.read(query,24)
            # Known forwarding query loads +98 then dispatches virtually.
            if b'\x98\x00\x00\x00' not in prefix:break
            clock=m.ptr(clock+0x98)
    return rows
if '--once' in sys.argv:
    try:
        result={'pid':pid,'read_only':True,'observation':observe(m,base),'playback':playback()}
        saved=ROOT/'research'/('body-snapshot-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
        saved.write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result['playback'],indent=2))
    finally:m.close()
    raise SystemExit(0)
out=ROOT/'research'/('gesture-capture-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
print('CAPTURE_STARTED '+str(out),flush=True)
start=time.monotonic();last=None
try:
    with out.open('x',encoding='utf8') as f:
        while time.monotonic()-start<(300 if '--long' in sys.argv else 120):
            m.bytes_read=0
            try:row={'observation':observe(m,base),'playback':playback()}
            except (OSError,ValueError,UnicodeError) as e:row={'error':str(e)}
            row.update(t=round(time.monotonic()-start,3),pid=pid,read_only=True)
            f.write(json.dumps(row)+'\n');f.flush()
            sig=json.dumps([row.get('observation',{}).get('upper'),[(r['channel'],r['resource'],[x['resource'] for x in r['chain']]) for r in row.get('playback',[])]])
            if sig!=last:print(json.dumps({'t':row['t'],'state':sig}),flush=True);last=sig
            time.sleep(.08)
finally:m.close()
print('CAPTURE_FINISHED',flush=True)
