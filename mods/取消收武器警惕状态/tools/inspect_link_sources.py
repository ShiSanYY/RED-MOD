"""Read current linked package identities and anchor selected immutable arrays to copies."""
import hashlib
import json
import struct
from pathlib import Path
from capture_alert import ROOT, Reader, find_game, inspect, frame
from decode_graph_conditions import expression


def main():
    initial=inspect();game=find_game()
    if not game or initial['pid']!=game[0] or not initial['actor_survey']['stable']:
        raise ValueError('Stable current player required')
    r=Reader(*game[:3])
    try:snapshot=frame(r,game[1],0x6c29760)
    finally:r.close()
    if not snapshot['stable']:raise ValueError('Unstable chart')
    queue=[int(c['node_pointer'],16) for c in snapshot['channels']]
    visited={};selected=[]
    wanted={'upperaction/1_pc/1_phm/common_upper_branchset','loweraction/1_pc/1_phm/common_lower_branchset'}
    while queue and len(visited)<256:
        package=queue.pop(0)
        if package in visited:continue
        if find_game()!=game:raise ValueError('Process changed')
        r=Reader(*game[:3])
        try:
            name=r.read(r.ptr(r.ptr(package+0x18)),128).split(b'\0')[0].decode('ascii')
            if not name.startswith(('upperaction/','loweraction/')):raise ValueError('Unexpected resource')
            visited[package]=name
            child_count=r.read(package+0x2a3,1)[0]
            if child_count:
                child_array=r.ptr(package+0x218)
                queue.extend(r.ptr(child_array+i*8) for i in range(child_count))
            if name not in wanted:continue
            header=r.read(package+0x100,0x100)
            u32=lambda off:struct.unpack_from('<I',header,off-0x100)[0]
            ptr=lambda off:struct.unpack_from('<Q',header,off-0x100)[0]
            direct_count=u32(0x130);directs=ptr(0x138)
            if not 1<=direct_count<=65535:raise ValueError('Bad direct count')
            anchor=r.read(directs,min(256,direct_count*52))
            source=ROOT.parent/'冥想功能/research/extracted/0010/actionchart/bin__'/f'{name}.paac'
            data=source.read_bytes();pos=data.find(anchor)
            if pos<0 or data.find(anchor,pos+1)>=0:raise ValueError('Ambiguous source anchor')
            target=ROOT/'research/extracted/0010/actionchart/bin__'/f'{name}.paac'
            if target.exists() and target.read_bytes()!=data:raise ValueError('Existing copy differs')
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():target.write_bytes(data)
            source_base=directs-pos
            words=ptr(0x110)-source_base;indices=ptr(0x128)-source_base
            word_bytes=u32(0x118);index_count=u32(0x120)
            if not (0<=words<words+word_bytes<=len(data) and 0<=indices<indices+index_count*2<=len(data) and pos+direct_count*52<=len(data)):
                raise ValueError('Array bounds')
            # Verify independent condition-array anchors, not just one record match.
            for address,offset,size in ((ptr(0x110),words,word_bytes),(ptr(0x128),indices,index_count*2)):
                n=min(size,256)
                if r.read(address,n)!=data[offset:offset+n]:raise ValueError('Condition anchor differs')
            offsets=[struct.unpack_from('<H',data,indices+i*2)[0]*4 for i in range(index_count)]
            unique=sorted(set(offsets));ends=dict(zip(unique,unique[1:]+[word_bytes]))
            if any(x>=word_bytes for x in unique):raise ValueError('Word offsets outside array')
            records=[]
            for ref in range(direct_count):
                raw=data[pos+ref*52:pos+(ref+1)*52]
                if struct.unpack_from('<I',raw,0x14)[0]!=0xd0bb6cbf:continue
                start=struct.unpack_from('<H',raw,0x24)[0];count=raw[0x2a]
                if start+count>index_count:raise ValueError('Condition span bounds')
                tokens=[]
                for index in range(start,start+count):
                    off=offsets[index];end=ends[off]
                    tokens.append({'index':index,'offset':off,'opcode':struct.unpack_from('<I',data,words+off)[0],
                        'payload_hex':data[words+off+4:words+end].hex()})
                records.append({'ref':ref,'raw':raw.hex(),'start':start,'count':count,'tokens':tokens,'expression':expression(tokens)})
            if r.read(package+0x100,0x100)!=header:raise ValueError('Package changed')
            selected.append({'name':name,'package':hex(package),'source':str(target.relative_to(ROOT)),
                'sha256':hashlib.sha256(data).hexdigest(),'header100':header.hex(),
                'layout':{'directs':pos,'direct_count':direct_count,'words':words,'word_bytes':word_bytes,'indices':indices,'index_count':index_count},'records':records})
        finally:r.close()
        if {s['name'] for s in selected}==wanted:break
    if {s['name'] for s in selected}!=wanted:raise ValueError('Required linked packages not found')
    output=ROOT/'research/linked_source_evidence.json'
    output.write_text(json.dumps({'pid':game[0],'scope':__doc__,'packages':selected,'visited':{hex(p):n for p,n in visited.items()}},indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),'packages':[{'name':s['name'],'records':s['records']} for s in selected]},indent=2))


if __name__=='__main__':main()
