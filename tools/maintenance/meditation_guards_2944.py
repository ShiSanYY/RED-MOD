"""Bind current development guards to reviewed relocated native functions."""
from audit_2944 import *

def main():
 p=pefile.PE(str(NEW),fast_load=True)
 mapping=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
 for key,value in json.loads((OUT/'extra-code-map.json').read_text('utf8')).items():
  assert len(value['candidates'])==1
  mapping[key]={'new':value['candidates'][0],'evidence':'unique masked native instruction context, extra-code-map.json','runtime_verified':False}
 save(OUT/'relocation-evidence.json',mapping)
 mod=ROOT/'mods/冥想功能';src=mod/'src/game-2944';out=mod/'build/game-2944';out.mkdir(parents=True,exist_ok=True)
 guard=(mod/'build/speed-effects-2850/entity_guards.hpp').read_text('utf8')
 def row(match):
  rva=int(mapping[match[1]]['new'],16)
  return '{'+hex(rva)+', {'+','.join(hex(b) for b in p.get_data(rva,16))+'}},'
 guard=re.sub(r'^\{(0x[0-9a-f]+), \{[^\n]+',row,guard,flags=re.M)
 (out/'entity_guards.hpp').write_text(guard,encoding='utf8')
 file=src/'native_input_code.hpp';text=file.read_text('utf8')
 def input_guard(match):
  size=int(match[1]);rva=int(match[3],16)
  return match[0].replace(match[2],','.join(hex(b) for b in p.get_data(rva,size)))
 text=re.sub(r'constexpr std::array<unsigned char,(\d+)> expected\{([^}]+)\};.*?m.read\(base\+(0x[0-9a-f]+)',input_guard,text,flags=re.S)
 file.write_text(text,encoding='utf8')
 file=src/'meditation_npc_speed.hpp';text=file.read_text('utf8');text=re.sub(r'getter_prefix\[\]="[a-f0-9]+"','getter_prefix[]="'+p.get_data(0x4fffc0,32).hex()+'"',text);file.write_text(text,encoding='utf8')
 file=src/'sequence_speed.inl';text=file.read_text('utf8');text=re.sub(r'const std::uint8_t expected\[\]=\{[^}]+\};','const std::uint8_t expected[]={'+','.join(hex(b) for b in p.get_data(0x21a1c60,5))+'};',text);file.write_text(text,encoding='utf8')
 save(mod/'research/update-2944/GUARDS.json',{'game_sha256':sha(NEW.read_bytes()),'entity_guards_sha256':sha(guard.encode()),'status':'exact bytes regenerated after relocation; semantic and runtime checks remain separate'})
 print('Updated entity, native input, NPC getter and world-time setter guards')

if __name__=='__main__':main()
