"""Bounded read-only category-4 cached name/key inventory, no lazy loading."""
import json
import struct
from datetime import datetime,timezone
from probe_running_game import ROOT,Reader
from probe_playback_clock import open_session
from probe_dance_request_definition import observe
from match_action_name_hashes import name_hash
def main():
    game,_=open_session();r=Reader(*game[:3]);found=[]
    try:
        root=r.ptr(game[1]+0x6c2afd8);u=lambda at:struct.unpack('<I',r.read(at,4))[0]
        count=u(root+8);buckets=u(root+0x68);table=r.ptr(root+0x78);rows=r.ptr(root+0x80);cache=r.ptr(root+0x58)
        if not 0<count<=4096 or not 0<buckets<=4096:raise ValueError('Catalog outside bounded survey')
        for b in range(buckets):
            n=u(table+b*0x100)
            if n>31:raise ValueError('Bucket overflow')
            for j in range(n):
                high,slot=struct.unpack('<II',r.read(table+b*0x100+8+j*8,8))
                if slot>=65536:raise ValueError('Row out of bounds')
                row=r.ptr(rows+slot*8);index=u(row+8)
                if index>=count or u(row+4)!=high:continue
                owner=r.ptr(cache+index*8)
                if not owner:continue
                if not 0<u(owner+0x58)<=256:continue
                array=r.ptr(owner+0x50);wrapper=r.ptr(array+8);chars=r.ptr(wrapper)
                text=r.read(chars,48).split(b'\0',1)[0]
                if text not in [b'cd_seq_skill_learned_sword']+[f'cd_seq_skill_learned_sword_0{i}'.encode() for i in range(1,5)]:continue
                checked=observe(game,high<<32)
                if not checked['links_stable']:raise ValueError('Catalog changed')
                found.append({'key':hex(high<<32),'name':text.decode(),'name_hash':hex(name_hash(text)),'index':index})
        if r.ptr(game[1]+0x6c2afd8)!=root or r.ptr(root+0x58)!=cache:raise ValueError('Root changed')
        report={'pid':game[0],'cached_count':count,'buckets':buckets,'definitions':found,'bytes_read':r.bytes_read,'read_only':True}
    finally:r.close()
    path=ROOT/'research/runtime_observations'/('cached_dances_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    path.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({'output':str(path),**report},indent=2))
if __name__=='__main__':main()
