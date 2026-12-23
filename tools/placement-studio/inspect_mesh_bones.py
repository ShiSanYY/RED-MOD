from export_models import *
folder=ROOT/'mods/马上武器安放/research/placement-studio/source'
for p in folder.glob('*.pac'):
 if 'horse' not in p.name:continue
 raw=p.read_bytes();data=decompress_type1_pac(raw,0);parser=PacParser();h=parser._parse_header(data);s=next(s for s in h['sections'] if s['index']==0);ds=parser._find_mesh_descriptors(data,s['offset'],s['size'])
 end=max(d.section0_offset+{4:64,3:58,2:52}[d.attr_count] for d in ds)
 print(p.name,'end',end,'tail',data[s['offset']+end:s['offset']+end+110].hex())
