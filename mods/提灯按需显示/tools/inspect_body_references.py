from observe import *
import re
pid,base,size,path=find_game();m=Reader(pid,base,size)
samples=sorted((ROOT/'research').glob('body-failure-*.jsonl'))[-1]
refs=set();observed=set()
for line in samples.read_text().splitlines():
    r=json.loads(line)
    if r['pid']!=pid:continue
    match=re.search(r'body refs=([0-9A-F]+),([0-9A-F]+)',r['detail'])
    if match:refs.update(int(x,16) for x in match.groups() if int(x,16))
    if r.get('upper',{}).get('index')==5:observed.add(r['upper']['state'])
result={'pid':pid,'read_only':True,'observed_state5':sorted(observed),'refs':[]}
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8);ctrl=m.ptr(m.ptr(actor+0x68)+0x40)
    holder=m.ptr(m.ptr(ctrl+0xe8)+0x88);slot=m.ptr(holder+0x88);package=m.ptr(slot);table=m.ptr(package+0x238)
    result['canonical_nodes']=[hex(m.ptr(table+i*8)) for i in range(4,8)]
    for ref in sorted(refs)[:16]:
        item={'address':hex(ref)}
        try:
            item['raw']=m.read(ref,32).hex()
            try:item['rtti']=m.rtti(ref)
            except (OSError,ValueError,UnicodeError):item['rtti']='unresolved'
        except (OSError,ValueError) as e:item['error']=str(e)
        result['refs'].append(item)
finally:m.close()
(ROOT/'research/body-reference-evidence-0.1.3.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
