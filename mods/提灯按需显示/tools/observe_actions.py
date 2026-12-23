"""Read only the current player's first sixteen base upper action definitions."""
from observe import *
game=find_game()
if not game:raise SystemExit('Game not running')
pid,base,size,path=game
with open(path,'rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=EXPECTED:raise SystemExit('Unsupported game')
m=Reader(pid,base,size)
try:
    actor=m.ptr(m.ptr(m.ptr(m.ptr(base+0x6c2d9f0)+0x30)+0x58)+0xd8)
    control=m.ptr(m.ptr(actor+0x68)+0x40); holder=m.ptr(m.ptr(control+0xe8)+0x88)
    slot=m.ptr(holder+0x88);package=m.ptr(slot)
    pname=m.read(m.ptr(m.ptr(package+0x18)),128).split(b'\0',1)[0].decode('ascii')
    if pname!='upperaction/1_pc/1_phm/basic_upper':raise ValueError('Not base upper: '+pname)
    table=m.ptr(package+0x238)
    rows=[]
    for i in range(16):
        node=m.ptr(table+i*8); config=m.ptr(node+0x38)
        rows.append({'index':i,'node':hex(node),'node_vtable':hex(m.ptr(node)-base),
          'owner_matches':m.ptr(node+0x10)==package,'node_raw':m.read(node,0x50).hex(),'config':hex(config),
          'config_prefix':m.read(config,0x98).hex(),'animation':list(struct.unpack('<HH',m.read(config+0x90,4)))})
    report={'pid':pid,'read_only':True,'game_sha256':EXPECTED,'package':hex(package),
      'package_vtable':hex(m.ptr(package)-base),'package_name':pname,'table':hex(table),
      'package_header':m.read(package+0x100,0x150).hex(),'rows':rows}
finally:m.close()
out=ROOT/'research'/('action-definitions-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json' if '--snapshot' in sys.argv else 'action-definitions.json')
out.write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps({**{k:v for k,v in report.items() if k not in ('package_header','rows')},
  'rows':[{k:v for k,v in r.items() if k!='config_prefix'} for r in rows]},indent=2))
