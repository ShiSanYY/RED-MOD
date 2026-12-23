from probe_mount import *
g=find_game();r=Reader(*g[:3]);w=r.ptr(g[1]+0x6c2d9f0);m=r.ptr(w+0x30);a=r.ptr(m+0x128);out={'pid':g[0],'header':r.read(m+0x100,128).hex(),'rows':[]}
for i in range(32):
 p=r.ptr(a+i*8)
 try: out['rows'].append([i,hex(p),r.read(p,8).hex(),r.read(p+0x60,8).hex()])
 except OSError: pass
r.close();(MOD/'research/registry-failure.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
