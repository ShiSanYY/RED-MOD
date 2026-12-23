"""Read-only actor-to-assembly-node proof for player-only replacement research."""
import sys,json,hashlib,struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
def main():
 g=find_game();assert g
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
 r=Reader(*g[:3])
 try:
  world=r.ptr(g[1]+0x6c2d9f0);user=r.ptr(r.ptr(world+0x30)+0x58);actor=r.ptr(user+0xd8)
  control=r.ptr(r.ptr(actor+0x68)+0x40)
  assert r.rtti(control)['type']=='.?AVClientCharacterControlActorComponent@pa@@'
  state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28
  node=r.ptr(state+0xa0);wrapper=r.ptr(node+0x18);p,n=struct.unpack('<QI',r.read(wrapper,12));assert 0<n<512
  appearance=r.read(p,n).decode('ascii');assert appearance.startswith('character/appearance/')
  data,count=struct.unpack('<QI',r.read(node+0x58,12));assert count<=96
  out=dict(pid=g[0],read_only=True,actor=hex(actor),control=hex(control),state=hex(state),assembly_node=hex(node),appearance=appearance,attached_count=count,node_header=r.read(node,0x88).hex(),status='pointer-chain-observed-no-hook-test')
 finally:r.close()
 path=ROOT/'research/player-only';path.mkdir(parents=True,exist_ok=True)
 (path/'scope-capture.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out))
if __name__=='__main__':main()
