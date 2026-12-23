"""Build exact scoped leaf guards from immutable movement condition evidence."""
from pathlib import Path
import hashlib
import json
import struct
from decode_graph_conditions import expression

ROOT=Path(__file__).resolve().parents[1]
SELECTED={
 'upperaction/1_pc/1_phm/basic_upper':[644,752,1204],
 'loweraction/1_pc/1_phm/basic_lower':[185],
 'upperaction/1_pc/1_phm/common_upper_branchset':[10883],
 'loweraction/1_pc/1_phm/common_lower_branchset':[1112,1520,1536,1865,1879,2471],
}

def main():
    if (ROOT/'build/trial-v5/LOADED.json').exists():raise ValueError('Do not regenerate resident build evidence')
    base=json.loads((ROOT/'research/decoded_graph_conditions.json').read_text())['charts']
    old=json.loads((ROOT/'research/runtime_observations/graph_inputs_20260908T145119580803Z.json').read_text())['charts']
    packages=[]
    for c in base:
        layout=dict(c['layout']);head=bytes.fromhex(next(x for x in old if x['chart']==c['chart'])['rows'][0]['package_header_100'])
        layout['direct_count']=struct.unpack_from('<I',head,0x30)[0]
        packages.append({'name':c['chart'],'source':c['source'],'sha256':c['sha256'],'layout':layout})
    packages+=json.loads((ROOT/'research/linked_source_evidence.json').read_text())['packages']
    out=[]
    text=['#pragma once','#include <cstdint>','namespace alert {',
      'inline constexpr unsigned char entry_code[]={0x8b,0x0b,0x41,0x89,0x4f,0x08};',
      'struct Guard {unsigned index,offset,size;unsigned char bytes[32];};',
      'struct Package {const char* name;unsigned word_bytes,index_count,channel;bool imported;};',
      'struct Expression {unsigned package,start,count,leaf_index;const Guard* guards;unsigned guard_count;};']
    ef=struct.pack('<5I',0xef,1,0,0,0)
    for package_id,c in enumerate(packages):
        data=(ROOT/c['source']).read_bytes();layout=c['layout']
        if hashlib.sha256(data).hexdigest()!=c['sha256']:raise ValueError('Source changed')
        offsets=[struct.unpack_from('<H',data,layout['indices']+i*2)[0]*4 for i in range(layout['index_count'])]
        unique=sorted(set(offsets));ends=dict(zip(unique,unique[1:]+[layout['word_bytes']]))
        spans={}
        for ref in range(layout['direct_count']):
            raw=data[layout['directs']+ref*52:layout['directs']+(ref+1)*52]
            start=struct.unpack_from('<H',raw,36)[0];count=raw[42]
            if start in SELECTED[c['name']]:
                if start in spans and spans[start]!=count:raise ValueError('Ambiguous span')
                spans[start]=count
        if sorted(spans)!=sorted(SELECTED[c['name']]):raise ValueError('Missing selected spans')
        for start,count in sorted(spans.items()):
            guards=[];tokens=[];leaves=[]
            for index in range(start,start+count):
                off=offsets[index];raw=data[layout['words']+off:layout['words']+ends[off]]
                if not 4<=len(raw)<=32:raise ValueError('Unexpected token size')
                guards.append({'index':index,'offset':off,'bytes':raw.hex()})
                tokens.append({'opcode':struct.unpack_from('<I',raw)[0],'payload_hex':raw[4:].hex()})
                if raw==ef:leaves.append(index)
            if len(leaves)!=1:raise ValueError('One exact eligibility leaf required')
            tree=expression(tokens)
            row={'package':package_id,'name':c['name'],'start':start,'count':count,'leaf_index':leaves[0],'guards':guards,'tree':tree};out.append(row)
            text.append(f'inline constexpr Guard g_{package_id}_{start}[]={{')
            for g in guards:text.append('{'+f"{g['index']},{g['offset']},{len(bytes.fromhex(g['bytes']))},"+'{'+','.join(hex(b) for b in bytes.fromhex(g['bytes']))+'}},')
            text.append('};')
    text.append('inline constexpr Package packages[]={')
    for c in packages:
        text.append('{"'+c['name']+'",'+f"{c['layout']['word_bytes']},{c['layout']['index_count']},{int(c['name'].startswith('lower'))},"+('true' if '/common_' in c['name'] else 'false')+'},')
    text.append('};\ninline constexpr Expression expressions[]={')
    for r in out:text.append('{'+f"{r['package']},{r['start']},{r['count']},{r['leaf_index']},g_{r['package']}_{r['start']},{len(r['guards'])}"+'},')
    text.append('};\n}')
    dest=ROOT/'src/trial-v5';dest.mkdir(exist_ok=True)
    (dest/'trial_evidence.hpp').write_text('\n'.join(text)+'\n',encoding='utf-8')
    (ROOT/'research/motion_term_evidence.json').write_text(json.dumps({'scope':__doc__,'packages':[{k:v for k,v in c.items() if k in ['name','sha256','layout','source']} for c in packages],'expressions':out},indent=2),encoding='utf-8')
    print({'packages':len(packages),'expressions':len(out),'scope':'exact eligibility leaf inside verified idle and locomotion selectors only'})

if __name__=='__main__':main()
