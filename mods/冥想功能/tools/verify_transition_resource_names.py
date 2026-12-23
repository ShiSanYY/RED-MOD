"""Read back names of at most 32 references from a same-process passive capture.

This is later readback, not an atomic snapshot of the original transition.
It cannot establish ownership, prevent address reuse, or authorize native calls.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import struct
from probe_playback_clock import open_session
from probe_running_game import ROOT,Reader
from match_action_name_hashes import name_hash


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    args=parser.parse_args()
    path=args.capture.resolve()
    path.relative_to((ROOT/'research/runtime_observations').resolve())
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    header=rows[0]
    game,_=open_session()
    if header.get('pid')!=game[0]:raise ValueError('Capture process differs')
    references={}
    for row in rows:
        if not row.get('association_stable'):continue
        for channel in row['clock_after']['channels']:
            for node in channel.get('query_chain',[]):
                entry=node.get('embedded_request')
                if not entry or entry['resource']=='0x0':continue
                raw=bytes.fromhex(entry['resource_bytes']);record=bytes.fromhex(entry['bytes'])
                vtable=struct.unpack_from('<Q',raw)[0];wrapper=struct.unpack_from('<Q',raw,0x18)[0]
                key=(entry['resource'],vtable,wrapper)
                references.setdefault(key,set()).add(struct.unpack_from('<I',record,0x10)[0])
    if len(references)>32:raise ValueError('Too many references for bounded readback')
    results=[]
    for (address,expected_table,expected_wrapper),keys in references.items():
        item={'resource':address,'observed_request_name_keys':[hex(v) for v in sorted(keys)]}
        reader=Reader(*game[:3])
        try:
            resource=int(address,16)
            table=reader.ptr(resource);wrapper=reader.ptr(resource+0x18)
            if (table,wrapper)!=(expected_table,expected_wrapper):raise ValueError('Reference header differs from capture')
            chars=reader.ptr(wrapper);cached=reader.read(wrapper+8,8)
            length,key=struct.unpack('<II',cached)
            raw=reader.read(chars,240)
            if b'\0' not in raw:raise ValueError('Name exceeds read limit')
            name=raw.split(b'\0',1)[0]
            if not name or not all(32<=v<127 for v in name):raise ValueError('Invalid name')
            stable=(reader.ptr(resource)==table and reader.ptr(resource+0x18)==wrapper and
                    reader.ptr(wrapper)==chars and reader.read(wrapper+8,8)==cached and
                    reader.read(chars,len(name)+1)==name+b'\0')
            item.update(name=name.decode('ascii'),readback_stable=stable,
                        cached_length=length,cached_hash=hex(key),length_matches=length==len(name),
                        hash_matches=key==name_hash(name),request_keys_match=keys=={key})
        except (OSError,ValueError,UnicodeError) as exc:item['error']=str(exc)
        finally:reader.close()
        results.append(item)
    report={'capture':str(path),'pid':game[0],'utc':datetime.now(timezone.utc).isoformat(),
            'scope':__doc__,'resources':results}
    output=path.with_suffix('.names.json')
    output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(output),**report},indent=2))


if __name__=='__main__':main()
