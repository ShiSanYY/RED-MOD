"""Read only pinned candidate entry bytes from the running game."""
from audit_update import *
from prepare_simple_updates import NEW_HASH
import sys
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game,Reader
def main():
 game=find_game();assert game and Path(game[3]).resolve()==NEW.resolve()
 assert hashlib.sha256(NEW.read_bytes()).hexdigest()==NEW_HASH
 pe=pefile.PE(str(NEW),fast_load=True);m=Reader(*game[:3])
 try:
  for name in ENTRIES:
   out=ROOT/'mods'/name/'research/update-2850';mapping=json.loads((out/'applied-map.json').read_text('utf8'));rows=[]
   for a,b in mapping.items():
    a=int(a,16);b=int(b,16)
    if not (0x100000<=a<0x50db000 or 0x7480000<=a<0x16000000):continue
    expected=pe.get_data(b,32);actual=m.read(game[1]+b,32)
    rows.append({'rva':hex(b),'length':32,'matches':actual==expected})
   if name=='冥想功能':
    rva=int(mapping['0xda883d0'],16);rows.append({'rva':hex(rva),'length':311,'matches':m.read(game[1]+rva,311)==pe.get_data(rva,311)})
   result={'pid':game[0],'read_only':True,'all_match':all(r['matches'] for r in rows),'checks':rows}
   (out/'live-code.json').write_text(json.dumps(result,indent=2),encoding='utf8')
   print(name,len(rows),'code checks;',result['all_match'])
 finally:m.close()
if __name__=='__main__':main()
