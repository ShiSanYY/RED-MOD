"""Native control-flow evidence for 2949; preserve operand/field differences."""
from audit_2949 import *
import pefile,re,struct
from compare_flow import compare

def main():
    old=pefile.PE(str(OLD),fast_load=True);new=pefile.PE(str(NEW),fast_load=True)
    mapping={};evidence={}
    for file in ['code-map.json','data-map.json','structural-candidates.json']:
        for k,v in json.loads((OUT/file).read_text('utf8')).items():
            if len(v['candidates'])==1:
                mapping[int(k,16)]=int(v['candidates'][0],16);evidence[k]=file
    for k,v in json.loads((OUT/'xref-short-candidates.json').read_text('utf8')).items():
        targets={r['target'] for r in v}
        if len(targets)==1:mapping[int(k,16)]=int(next(iter(targets)),16);evidence[k]='unique native caller contexts'
    targets={int(v,16) for values in json.loads((OUT/'inventory.json').read_text('utf8'))['references'].values() for v in values}
    excluded={0x10000,0x10110,0xf68b9,0x150b14d0,0x16b0e000,0x3f35098}
    for r in excluded:mapping.pop(r,None)
    results={};pending=dict(mapping)
    for round in range(3):
        for a,b in sorted(pending.items()):
            sec=old.get_section_by_rva(a)
            if not sec or not sec.Characteristics&0x20000000 or a in results:continue
            result=compare(old,new,a,b,limit=6000);results[a]=result
        pending={}
        for a,result in results.items():
            for kind in ['calls','rip','instruction_map']:
                for k,v in result[kind].items():
                    if kind=='instruction_map':v=[v]
                    k=int(k,16)
                    if k not in targets or k in excluded or len(v)!=1:continue
                    b=int(v[0],16)
                    if k in mapping:
                        assert mapping[k]==b,(hex(k),hex(mapping[k]),hex(b))
                    else:mapping[k]=b;pending[k]=b;evidence[hex(k)]='native '+kind+' in '+hex(a)
        print('round',round,'flow functions',len(results),'new targets',len(pending),flush=True)
    # Three exact vtable slots share a verified RTTI base. Preserve the slot offset.
    for a in (0x5b62658,0x5b62678):
        b=mapping[0x5b62640]+a-0x5b62640
        op=struct.unpack('<Q',old.get_data(a,8))[0]-old.OPTIONAL_HEADER.ImageBase
        np=struct.unpack('<Q',new.get_data(b,8))[0]-new.OPTIONAL_HEADER.ImageBase
        r=compare(old,new,op,np);results[op]=r
        mapping[a]=b;evidence[hex(a)]='verified vtable base/slot and native callee comparison'
    save(OUT/'FLOW.json',{hex(k):v for k,v in results.items()})
    save(OUT/'relocation-evidence.json',{hex(a):{'new':hex(b),'evidence':evidence.get(hex(a))} for a,b in sorted(mapping.items())})
    unresolved=sorted(targets-set(mapping)-excluded)
    save(OUT/'UNRESOLVED.json',list(map(hex,unresolved)))
    print('unresolved',list(map(hex,unresolved)))
    print('differences',[(hex(a),r['instructions'],r['differences'][:2]) for a,r in results.items() if r['differences']])

if __name__=='__main__':main()
