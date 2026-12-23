from export_models import *
p=ROOT/'mods/马上武器安放/research/placement-studio/source/cd_r0002_00_horse_body_0003.pac'
d=decompress_type1_pac(p.read_bytes(),0);p=PacParser();h=p._parse_header(d);sec={s['index']:s for s in h['sections']};ds=p._find_mesh_descriptors(d,sec[0]['offset'],sec[0]['size']);base,ix=p._find_section_layout(d,sec[4],ds,0,sum(x.index_counts[0] for x in ds))
at=sec[4]['offset']+base+sum(x.vertex_counts[0] for x in ds[:-1])*40
v=np.frombuffer(d,dtype='u1',count=ds[-1].vertex_counts[0]*40,offset=at).reshape(-1,40)
print('first body vertices',v[:8].tolist())
for off in (20,24,28,32,36):
 b=v[:,off:off+4].copy();u=b.view('<u4').ravel();print(off,'mean',b.mean(0),'byte sums percentiles',np.percentile(b.sum(1),[0,10,50,90,100]),'packed max',((u>>0)&1023).max(),((u>>10)&1023).max(),((u>>20)&1023).max(),(u>>30).max())
