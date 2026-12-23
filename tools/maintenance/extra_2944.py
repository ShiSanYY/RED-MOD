"""Supplement relocation evidence with reviewed dispatch and native-global links."""
from audit_2944 import *

def main():
 p=pefile.PE(str(NEW),fast_load=True);old=pefile.PE(str(OLD),fast_load=True)
 mapped=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
 updates={0x5c355c8:0x5d51620,0x6c328b0:0x6d6e410,0x6c2e2e8:0x6d69ac8,0xc532d0:0xcd8ec0,0x2bad9ca:0x2c7beda,0x3b773cd:0x3c6194d,0x26e3bb0:0x27a5c40,0x282a470:0x28f2bf0,0x1298140:0x1325de0,0x1298198:0x1325e38}
 for k,v in updates.items():mapped[hex(k)]={'new':hex(v),'evidence':'reviewed native function/RTTI-slot/global operand; VT tables and LIVE evidence retained','runtime_verified':False}
 for k in ['0x10000','0x10110','0x150b14d0','0xf68b9']:mapped.pop(k,None)
 # Protected entry jump destinations have changed independently of their entry.
 for k,v in list(mapped.items()):
  a=int(k,16);b=int(v['new'],16);ob=old.get_data(a,5);nb=p.get_data(b,5)
  if len(ob)==len(nb)==5 and ob[0]==nb[0]==0xe9:
   ot=a+5+struct.unpack('<i',ob[1:])[0];nt=b+5+struct.unpack('<i',nb[1:])[0]
   mapped.setdefault(hex(ot),{'new':hex(nt),'evidence':'direct E9 target of verified mapped entry '+k,'runtime_verified':False})
 save(OUT/'relocation-evidence.json',mapped)
 src=ROOT/'mods/冥想功能/src/game-2944'
 for file in src.rglob('*'):
  if not file.is_file():continue
  text=file.read_text('utf8')
  text=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:hex(updates.get(int(m[1],16),int(m[1],16))),text)
  if file.name in ['meditation_weather.hpp']:
   text=text.replace('environment+0xee0','environment+0xf68')
  if file.name=='sequence_menu_return.hpp':text=text.replace('service+0x8d0','service+0x8d8')
  if file.name=='sequence_equipment.inl':
   text=re.sub(r'code\(0x2c7beda,"[0-9a-f]+"\)', 'code(0x2c7beda,"'+p.get_data(0x2c7beda,32).hex()+'")',text)
  if file.name in ['meditation_weather.hpp','meditation_environment_speed.hpp']:
   rvas=[0x3dc5080,0xcd8ec0,0xcdcac0,0x3dc46d0] if file.name=='meditation_weather.hpp' else [0x3b4bda1,0x3dcf3d2,0x3c6194d]
   index=[0]
   def prefix(m):
    rva=rvas[index[0]];index[0]+=1;return '"'+p.get_data(rva,len(m[1])//2).hex()+'"'
   text=re.sub(r'"([a-f0-9]{40,})"',prefix,text);assert index[0]==len(rvas)
  file.write_text(text,encoding='utf8')
 print('Supplemental mappings and meditation development source updated')

if __name__=='__main__':main()
