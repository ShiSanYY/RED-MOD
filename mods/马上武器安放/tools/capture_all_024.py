"""One 90-second session: action/equipment/IK and horse/bone/parent capture."""
from probe_mount import *
import subprocess
folder=MOD/'research/bone-follow-0.2.4/capture';folder.mkdir(parents=True,exist_ok=True)
tools=MOD/'tools'
action=(tools/'capture_handoff_022.py').read_text('utf8').replace('research/placement-0.2.2/capture','research/bone-follow-0.2.4/capture')
horse=(tools/'capture_obstacle_horse_022.py').read_text('utf8').replace('research/placement-0.2.2/capture','research/bone-follow-0.2.4/capture')
helper='''
def details(r,root):
 r.bytes_read=0;u=lambda a,n:int.from_bytes(r.read(a,n),'little')
 cache=r.ptr(root+0x110);table=r.ptr(r.ptr(cache+0x20));rows=r.ptr(table);count=u(table+8,4);assert 0<count<=512
 result={}
 for j in range(count):
  r.bytes_read=0;mesh,desc=struct.unpack('<QQ',r.read(rows+j*16,16))
  if r.ptr(desc)!=r.base+0x5a2a530 or u(desc+0x58,4)!=46:continue
  if name(r,u(desc+0x28,4))!='Bip01 Spine3':continue
  anim=r.ptr(mesh+0xa8);active=u(anim+0x28,1);assert active<2
  buf=r.ptr(anim+0x18+active*8);skel=r.ptr(buf+0x68);lod=u(r.ptr(r.ptr(anim+0x178)+0x1c0)+0xec,1);assert lod<8
  mapped=u(r.ptr(skel+0x68+lod*8)+92,2);assert mapped<512
  matrix=r.ptr(r.ptr(anim+0x90))+mapped*64
  result={'mesh':hex(mesh),'descriptor':hex(desc),'lod':lod,'flags':u(mesh+0x190,1),'index':46,'mapped':mapped,'matrix':struct.unpack('<16f',r.read(matrix,64))};break
 parents=[];current=root;seen=set()
 for depth in range(8):
  r.bytes_read=0
  if current in seen:break
  seen.add(current);ref=r.ptr(current+0x80)
  if not ref:break
  current=weak(r,ref);parents.append(scene(r,current))
 result['parents']=parents;return result
'''
horse=horse.replace(';break',";row['bone_and_parents']=details(r,root);break").replace('from probe_mount import *','from probe_mount import *\n'+helper)
# Generate project-owned companions before executing; target process access is VM_READ only.
paths=[]
for label,source in [('actions',action),('horse',horse)]:
 p=tools/('capture_024_'+label+'.py');p.write_text(source,encoding='utf8');paths.append(p)
processes=[]
for path in paths:
 log=(folder/(path.stem+'.log')).open('wb');processes.append((subprocess.Popen([sys.executable,str(path)],stdout=log,stderr=subprocess.STDOUT),log))
print('CAPTURE_STARTED: actions/equipment/IK + horse/bone/parent; 90 seconds',flush=True)
codes=[]
for process,log in processes:codes.append(process.wait());log.close()
print('CAPTURE_COMPLETE '+json.dumps({'exit_codes':codes,'folder':str(folder)}),flush=True)
if any(codes):raise SystemExit(1)
