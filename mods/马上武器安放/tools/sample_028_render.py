"""Bounded VM_READ-only sampler: component opacity, renderer byte and draw clock.

No hooks, writes, remote calls, or game-directory output. Requires installed 0.2.7.
"""
from probe_mount import *
import hashlib, pefile
sys.path.insert(0,str(ROOT/'tools/maintenance'))
import live_conflict_audit as audit

def main():
 p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=180);args=p.parse_args()
 if not 1<=args.seconds<=600:raise ValueError('bounded duration required')
 g=find_game()
 if not g:raise RuntimeError('game not running')
 loaded=next(x for x in audit.modules(g[0]) if x['name']=='MaShangWuQiAnFang.asi')
 local=MOD/'build/0.2.7/MaShangWuQiAnFang.asi'
 def digest(path):
  with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
 if digest(local)!=digest(loaded['path']):raise RuntimeError('loaded ASI differs from sealed 0.2.7')
 pe=pefile.PE(str(local),fast_load=True)
 symbols=json.loads((MOD/'research/fade-failure-0.2.8/PDB-SYMBOLS.json').read_text())
 sym=next(s for s in symbols if s['name'].endswith('::draw_fade'))
 fade=loaded['base']+pe.sections[sym['section']-1].VirtualAddress+sym['offset']
 out=MOD/'research/fade-failure-0.2.8'/('render-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.jsonl')
 r=Reader(*g[:3])
 try:
  state=capture(r,False);sword=next(a for a in state['attachments'] if a['name']=='CD_TwoHandWeapon_Sword')
  mesh=int(sword['component'],16);record=int(sword['record'],16);entity=int(sword['scene']['entity'],16)
  control=int(state['control'],16);sub=r.ptr(r.ptr(r.ptr(control+0x130))+8)
  player=r.ptr(weak(r,r.ptr(sub+0x50))+0x200);holder=r.ptr(r.ptr(player+0x1c8)+8)
  with out.open('w',encoding='utf8',buffering=1) as f:
   f.write(json.dumps({'pid':g[0],'read_only':True,'asi_sha256':digest(local),'sword':sword,'seconds':args.seconds})+'\n')
   print('READY '+str(out),flush=True)
   start=time.perf_counter();last=None;last_saved=-1.;count=0;errors=0
   while time.perf_counter()-start<args.seconds:
    r.bytes_read=0
    t=time.perf_counter()-start
    try:
     if weak(r,r.ptr(record+0x28))!=mesh or r.ptr(mesh)!=g[1]+0x5a33e40:raise ValueError('sword identity changed')
     # Native 2cc879d/2cc87c0: renderer row is 80 bytes, opacity at +31.
     render=r.ptr(mesh+0xb8);handle=r.ptr(render+0xb8);item=r.ptr(handle);pool=r.ptr(item+0x20)
     index=struct.unpack('<I',r.read(item+0x30,4))[0]
     if index>1000000:raise ValueError('renderer index outside bound')
     packed=r.read(r.ptr(pool+0x30)+index*80+0x1c,4)
     child=r.ptr(holder+0x38);leaf=r.ptr(child+0x98)
     if r.ptr(leaf)!=g[1]+0x5a49ef0:raise ValueError('unknown current leaf')
     clock=r.read(leaf+0xe0,0x24)
     private=r.read(fade+368,16)
     data={'opacity':struct.unpack('<f',r.read(mesh+0xf4,4))[0],
       'render_alpha':packed[3],'render_flags':packed.hex(),'component_flags':r.read(mesh+0x1a,1)[0],
       'model_type':r.read(mesh+0x250,1)[0],'sockets':r.read(entity+0x258,8).hex(),
       'leaf':hex(leaf),'request':struct.unpack_from('<I',clock)[0],
       'duration':struct.unpack_from('<f',clock,16)[0],'current':struct.unpack_from('<f',clock,32)[0],
       'fade_original':struct.unpack_from('<f',private)[0],'fade_written':struct.unpack_from('<f',private,4)[0],
       'fade_progress':struct.unpack_from('<f',private,8)[0],'fade_flags':list(private[12:15])}
     key=(data['opacity'],data['render_alpha'],data['fade_written'],data['request'],data['sockets'])
     if key!=last or t-last_saved>.05:
      f.write(json.dumps({'t':t,**data})+'\n');count+=1;last=key;last_saved=t
    except (OSError,ValueError) as err:
     errors+=1
     if errors<=10:f.write(json.dumps({'t':t,'error':str(err)})+'\n')
     if errors>100:break
    time.sleep(.002)
   f.write(json.dumps({'complete':True,'samples':count,'errors':errors})+'\n')
   print(json.dumps({'output':str(out),'samples':count,'errors':errors}),flush=True)
 finally:r.close()
if __name__=='__main__':main()
