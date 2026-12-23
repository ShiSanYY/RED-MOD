"""Read-only exact elemental condition identities for the skill mod."""
from live_2944 import *

def main():
 g=find_game();assert g
 assert sha(Path(g[3]).read_bytes())=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
 r=Reader(*g[:3]);base=g[1];out={'pid':g[0],'read_only':True,'slots':[]}
 try:
  def u(p,n=4):return int.from_bytes(r.read(p,n),'little')
  table=r.ptr(base+0x6d69ae0);conditions=r.ptr(base+0x6d6aa38)
  out['equip_count']=u(table+8);out['condition_count']=u(conditions+8);out['equip_slot']=u(table+0xaa,2)
  root=r.ptr(r.ptr(table+0x58)+out['equip_slot']*8);out['equip_key']=u(root)
  ptr,n,cap=struct.unpack('<QII',r.read(root+0x68,16));assert n==5 and n<=cap<100
  ca=r.ptr(conditions+0x58);knowledge=r.ptr(r.ptr(base+0x6d69ab8)+0x58)
  for i in range(n):
   name,index=struct.unpack('<HH',r.read(ptr+i*4,4));row={'name':name,'condition':index}
   if index!=65535:
    cr=r.ptr(ca+index*8);logic=r.ptr(cr+0x18);left=r.ptr(logic+8);right=r.ptr(logic+16)
    row.update(key=u(cr),logic_vt=hex(r.ptr(logic)-base),left_vt=hex(r.ptr(left)-base),right_vt=hex(r.ptr(right)-base),context=r.ptr(left+0x10),knowledge=u(left+0x18,2),level=u(left+0x1c),dynamic=u(left+0x20,1),equip=u(right+0x18))
    row['knowledge_key']=u(r.ptr(knowledge+row['knowledge']*8))
   out['slots'].append(row)
 finally:out['bytes_read']=r.bytes_read;r.close()
 save(ROOT/'mods/技能升级解限和派遣任务要求解除/research/update-2944/ELEMENT-SLOTS.json',out)
 print(json.dumps(out,indent=2))

if __name__=='__main__':main()
