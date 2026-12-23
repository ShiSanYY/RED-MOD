import importlib.util,sys,json,struct
from pathlib import Path
m=Path('mods/马上武器安放');p=m/'research/public/CDMW-Full/tools/placement_studio/paac_layout.py';sp=importlib.util.spec_from_file_location('read_layout_ref',p);mref=importlib.util.module_from_spec(sp);sys.modules[sp.name]=mref;sp.loader.exec_module(mref)
for name,indices in [('ride_upper',[55,58]),('ride_weapon_upper',[23]),('ride_weapon_twohandsword_upper',[2])]:
 d=next((m/'research/extracted').rglob(name+'.paac')).read_bytes()
 try:a,t,b,*_=mref.read_layout(d)
 except Exception as e:print(name,type(e).__name__,e);continue
 print(name)
 for i in indices:
  print('action',i,'clip',t[1][a[i].clip_index])
  for ref in a[i].events:
   o=ref.word_offset*4;k=struct.unpack_from('<H',b,o)[0];print(ref.begin,ref.end,'kind',k,'offset',hex(o),'bytes',bytes(b[o:o+48]).hex())
