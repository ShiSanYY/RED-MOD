from probe_mount import *
folder=MOD/'research/draw-stow-left';source=folder/'20260915T130808Z.jsonl';states={}
for line in source.read_text().splitlines():
 row=json.loads(line)
 for entry in row.get('layout',[]):
  if entry.get('identity_stable') and entry.get('child_0x40'):states[entry['state_18']]=entry
r=Reader(*find_game()[:3]);out={'pid':r.pid if hasattr(r,'pid') else 9552,'read_only':True,'states':[]}
try:
 for addr,entry in states.items():
  r.bytes_read=0;item={'state':addr,'saved':entry,'blocks':[]};out['states'].append(item)
  try:
   at=int(entry['child_0x40']['address'],16);saved=bytes.fromhex(entry['child_0x40']['bytes']);now=r.read(at,128)
   if now[:64]!=saved[:64]:item['error']='state configuration identity changed';continue
   item['configuration']=r.read(int(entry['child_0x38']['address'],16),256).hex()
   array,count=struct.unpack_from('<QI',now,0x30)
   if not 0<count<=32 or array<0x10000:item['error']='bounded array unavailable';continue
   raw=r.read(array,min(count*32,512));item['entries_raw']=raw.hex();item['entries_address']=hex(array)
   queue=[(array,raw,0)];seen={array}
   while queue:
    owner,block,depth=queue.pop(0)
    if depth>=2:continue
    for off in range(0,len(block)-7,8):
     p=struct.unpack_from('<Q',block,off)[0]
     if not 0x10000<=p<0x800000000000 or p in seen:continue
     seen.add(p)
     try:
      value=r.read(p,256);item['blocks'].append({'owner':hex(owner),'offset':hex(off),'address':hex(p),'bytes':value.hex()});queue.append((p,value,depth+1))
     except (OSError,ValueError):pass
     if len(seen)>=80:break
    if len(seen)>=80:break
  except (OSError,ValueError) as e:item['error']=str(e)
finally:r.close()
path=folder/'recorded-state-resources.json';path.write_text(json.dumps(out,indent=2),encoding='utf8');print('saved',len(out['states']),'states; errors',sum('error' in x for x in out['states']))
