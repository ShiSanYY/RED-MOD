from export_models import *
folder=ROOT/'mods/马上武器安放/research/placement-studio/source'
bones=json.loads((folder/'horse-skeleton.json').read_text());byhash={b['hash']:b for b in bones}
for p in folder.glob('*.pac'):
 if 'horse' not in p.name:continue
 data=decompress_type1_pac(p.read_bytes(),0);parser=PacParser();h=parser._parse_header(data);s=next(s for s in h['sections'] if s['index']==0);region=data[s['offset']:s['offset']+s['size']];hits=[]
 for at in range(len(region)-6):
  n=struct.unpack_from('<H',region,at)[0]
  if not 1<=n<=160 or at+2+n*4>len(region):continue
  keys=struct.unpack_from('<'+str(n)+'I',region,at+2)
  if len(set(keys))==n and all(k in byhash for k in keys):hits.append((at,n))
 print(p.name,hits)
