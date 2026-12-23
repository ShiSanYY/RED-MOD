from pathlib import Path
import sys,struct,json
M=Path('E:/RED MOD/mods/黑龙2');D=M/'research/scoped-flight-0.3.6';D.mkdir(exist_ok=True);sys.path.insert(0,str(M/'tools/dependencies'));import process_readonly as p
pid=p.process_id();mods=p.modules(pid);base=next(x['base'] for x in mods if x['name'].lower()=='crimsondesert.exe');h=p.K.OpenProcess(0x10,False,pid)
def q(a):return struct.unpack('<Q',p.read(h,a,8))[0]
def typ(a):
 try:
  vt=q(a);col=q(vt-8);rva=struct.unpack('<I',p.read(h,col+12,4))[0];return p.read(h,base+rva+16,100).split(b'\0')[0].decode('ascii')
 except:return '?'
rows=[]
try:
 world=q(base+0x6d69190);manager=q(world+0x30);user=q(manager+0x58);player=q(user+0xd8)
 for label,a in [('player',player),('player+a0',q(player+0xa0)),('a0+d0',q(q(player+0xa0)+0xd0))]:
  rows.append({'label':label,'address':hex(a),'type':typ(a),'fields':[{ 'offset':hex(off),'value':hex(q(a+off)),'type':typ(q(a+off))} for off in [8,0x18,0x30,0x48,0x60,0x68,0xa0] if a]})
finally:p.K.CloseHandle(h)
(D/'MOUNT-LINK-SAMPLE.json').write_text(json.dumps({'pid':pid,'rows':rows},indent=2),'utf8');print(json.dumps(rows))
