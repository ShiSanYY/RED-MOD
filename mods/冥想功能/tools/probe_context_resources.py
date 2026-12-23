"""One bounded read-only resource-link observation; never invokes game code."""
import argparse
import json
import struct
from datetime import datetime, timezone
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame


def observe(reader,base,anchor,survey_meditation=False,ui_candidate=False):
    before=frame(reader,base,anchor,ui_candidate)
    if not before['stable']:raise ValueError('Unstable actor links')
    controller=int(before['controller'],16)
    control=reader.ptr(controller+0xe8);holder=reader.ptr(control+0x88)
    checks=[];result=[]
    def read(address,length):
        data=reader.read(address,length);checks.append((address,data));return data
    def ptr(address):return struct.unpack('<Q',read(address,8))[0]
    for c in before['channels']:
        slot=ptr(holder+0x88+8*c['channel'])
        package=ptr(slot+8);context=ptr(slot+16)
        if context!=int(c['context_pointer'],16):raise ValueError('Context changed')
        start=ptr(package+0x228);count=struct.unpack('<H',read(package+0x2a0,2))[0]
        delta=context-start
        if not 0<count<=8192 or delta<0 or delta%276 or delta//276>=count:
            raise ValueError('Context is not a validated 276-byte table entry')
        descriptor=read(context,276)
        first=struct.unpack_from('<I',descriptor,0x54)[0]
        length=struct.unpack_from('<H',descriptor,0xea)[0]
        table=ptr(package+0x238)
        capacity=struct.unpack('<I',read(package+0x240,4))[0]
        if not 0<=length<=16 or not 0<=first<=capacity<=16384 or first+length>capacity:
            raise ValueError('Resource-list limits exceeded or unexpected layout')
        entries=[]
        selected=list(range(first,first+length))
        if survey_meditation and c['channel']==0:
            if c['chart']!='upperaction/1_pc/1_phm/basic_upper':raise ValueError('Basic upper required for scoped survey')
            selected=[271,272,273]
            if max(selected)>=capacity:raise ValueError('Survey index outside list')
        for i in selected:
            entry=ptr(table+8*i)
            item={'index':i,'address':hex(entry)}
            if entry:
                raw=read(entry,0x50);item['raw']=raw.hex()
                header=struct.unpack_from('<Q',raw,0x38)[0]
                item['serialized_header_address']=hex(header)
                item['serialized_header']=read(header,0x9c).hex()
                path_count=struct.unpack('<I',read(package+0x48,4))[0]
                path_data=ptr(package+0x38);path_offsets=ptr(package+0x40)
                item['path_index_candidates']=[]
                for field in (0x90,0x92):
                    index=struct.unpack_from('<H',bytes.fromhex(item['serialized_header']),field)[0]
                    candidate={'field':hex(field),'index':index,'table_count':path_count}
                    if 0<path_count<=8192 and index<path_count:
                        offset=struct.unpack('<I',read(path_offsets+4*index,4))[0]
                        if offset>4*1024*1024:raise ValueError('Path offset exceeds limit')
                        encoded=reader.read(path_data+offset,240).split(b'\0',1)[0]
                        if len(encoded)==240 or not all(32<=x<127 for x in encoded):raise ValueError('Invalid path candidate')
                        checks.append((path_data+offset,encoded+b'\0'))
                        candidate['path']=encoded.decode('ascii')
                    item['path_index_candidates'].append(candidate)
                resource=struct.unpack_from('<Q',raw,0x40)[0]
                item['resource_address']=hex(resource)
                if resource:
                    item['resource_bytes']=read(resource,128).hex()
                    try:
                        item['resource_rtti']=reader.rtti(resource)
                        complete=resource-item['resource_rtti']['subobject_offset']
                        item['complete_object_address']=hex(complete)
                        item['complete_object_bytes']=read(complete,128).hex()
                    except (OSError,ValueError,UnicodeError) as exc:item['resource_rtti_error']=str(exc)
            entries.append(item)
        result.append({'channel':c['channel'],'chart':c['chart'],'table_count':count,
            'validated_table_index':delta//276,'descriptor':descriptor.hex(),'entries':entries,
            'selected_resource_survey':bool(survey_meditation and c['channel']==0)})
    after=frame(reader,base,anchor,ui_candidate)
    stable=(after['stable'] and after['actor']==before['actor'] and
        after['channels']==before['channels'] and all(reader.read(a,len(b))==b for a,b in checks))
    return {'stable':stable,'scope':'Resource association candidates; not a playback interface',
            'actor':before['actor'],'actor_source':before['actor_source'],'channels':result,'bytes_read':reader.bytes_read}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--survey-meditation',action='store_true');parser.add_argument('--ui-candidate',action='store_true');args=parser.parse_args()
    initial=inspect()
    if initial.get('status')=='not_running':print(json.dumps(initial));return
    if initial.get('actor_survey',{}).get('identity')!='Kliff' or not initial['actor_survey'].get('stable'):
        raise ValueError('Stable Kliff required')
    game=find_game()
    if not game or game[0]!=initial['pid']:raise ValueError('Game changed')
    scan=json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors={int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors)!=1:raise ValueError('Ambiguous anchor')
    reader=Reader(*game[:3])
    try:result=observe(reader,game[1],anchors.pop(),args.survey_meditation,args.ui_candidate)
    finally:reader.close()
    result['utc']=datetime.now(timezone.utc).isoformat()
    path=ROOT/'research/runtime_observations'/('context_resources_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(path),'stable':result['stable'],'bytes_read':result['bytes_read']}))


if __name__=='__main__':main()
