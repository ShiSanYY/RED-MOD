"""Check original bytes in the clean running process; no process mutation."""
from live_2944 import *
def main():
 game=find_game();assert game
 pid,base,size,path=game;assert Path(path).resolve()==NEW.resolve()
 report=json.loads((OUT/'HOOK-RANGES.json').read_text('utf8'));m=Reader(pid,base,size);checks=[]
 try:
  for hook in report['hooks']:
   r=int(hook['rva'],16);data=m.read(base+r,16)
   checks.append({'mod':hook['mod'],'rva':hook['rva'],'original':data.hex()==hook['native_bytes']})
  slot=m.ptr(base+0x5b62658);assert slot==base+0x2e6da20
 finally:m.close()
 save(OUT/'LIVE-HOOKS.json',{'pid':pid,'access':'PROCESS_VM_READ','checks':checks,'all_original':all(r['original'] for r in checks),'clock_vtable_original':True,'game_writes':False})
 assert all(r['original'] for r in checks);print('PASS',len(checks),'original hook entries and meditation clock slot')
if __name__=='__main__':main()
