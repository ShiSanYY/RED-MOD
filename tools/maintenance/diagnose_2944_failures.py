"""Inspect shipped ASI data using matching local PDBs; VM_READ only."""
from live_2944 import *
import live_conflict_audit as audit
def symbols(path):
 d=path.read_bytes();block,_,_,size,_,index=struct.unpack_from('<6I',d,32)
 ids=struct.unpack_from('<'+str((size+block-1)//block)+'I',d,index*block)
 directory=b''.join(d[i*block:(i+1)*block] for i in ids)[:size]
 n=struct.unpack_from('<I',directory)[0];sizes=struct.unpack_from('<'+str(n)+'I',directory,4);pos=4+4*n;streams=[]
 for size in sizes:
  count=0 if size==0xffffffff else (size+block-1)//block
  ids=struct.unpack_from('<'+str(count)+'I',directory,pos);pos+=count*4
  streams.append(b''.join(d[i*block:(i+1)*block] for i in ids)[:size])
 stream=streams[struct.unpack_from('<H',streams[3],20)[0]];pos=0;out=[]
 while pos+4<=len(stream):
  length,kind=struct.unpack_from('<HH',stream,pos);body=stream[pos+4:pos+length+2]
  if kind in (0x110c,0x110d) and len(body)>10:
   typ,offset,section=struct.unpack_from('<IIH',body);name=body[10:].split(b'\0')[0].decode('utf8','replace')
   out.append({'name':name,'offset':offset,'section':section})
  pos+=length+2
 return out
def main():
 g=find_game();assert g;mods=audit.modules(g[0]);m=Reader(*g[:3]);result={'pid':g[0],'modules':mods,'symbols':{}}
 try:
  for folder,stem,wanted in [('取消收武器警惕状态','QuXiaoJingJieZhuangTai',['release_status','mode','enters','blocked','rejected','unavailable','matched_package','changed_package']),('提灯按需显示','TiDengYinCang',['status','last_pose','failed','hidden_frames','raised_frames']),('马上武器安放','MaShangWuQiAnFang',['settings','bone_follower','bone_binding'])]:
   module=next(v for v in mods if v['name']==stem+'.asi');b=ROOT/'mods'/folder/'build/game-2944';local=b/(stem+'.asi')
   assert sha(local.read_bytes())==sha(Path(module['path']).read_bytes())
   pe=pefile.PE(str(local),fast_load=True);rows=[]
   for s in symbols(b/(stem+'.pdb')):
    if s['name'].split('::')[-1] not in wanted:continue
    address=module['base']+pe.sections[s['section']-1].VirtualAddress+s['offset'];data=m.read(address,112)
    rows.append({**s,'address':hex(address),'raw':data.hex(),'u32':struct.unpack_from('<I',data)[0],'u64':struct.unpack_from('<Q',data)[0]})
   result['symbols'][folder]=rows
 finally:m.close()
 save(OUT/'FAILURES-LIVE.json',result)
 for name,rows in result['symbols'].items():print(name,[(r['name'],r['u32'],r['u64']) for r in rows])
if __name__=='__main__':main()
