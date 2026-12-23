"""Expanded both-mount data assets. Build from pinned project native copies."""
from pathlib import Path
import sys,json,hashlib,struct
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];OUT=MOD/'build/expanded-0.3.0-2976/data'
sys.path.insert(0,str(MOD/'tools'));import build_assets as old

def sha(b):return hashlib.sha256(b).hexdigest()
def need(c,msg):
 if not c:raise ValueError(msg)
def speed_patch(data,spec):
 need(sha(data)==spec['chart_sha256'],'Unexpected native lower chart')
 actions,tables,*_=old.paac_layout.read_layout(data);new=bytearray(data);spans=[]
 for a in spec['actions']:
  actual=actions[a['index']];clip=tables[1][actual.clip_index];blend=tables[5][actual.blend_index] if actual.blend_index<len(tables[5]) else None
  need(clip==a['clip'] and blend==a['blend'],'Flight animation identity changed')
  need(any(x in clip for x in ['/cd_m0004_00_dragon/','/cd_m0004_00_wyvern/']) and 'air_' in clip and not any(x in clip for x in ['dodge','avoid','land','ground','pushwall','break','flystart']),'Not a conventional flight/dive action')
  for change in a['changes']:
   offset=change['offset'];before=bytes.fromhex(change['original']);after=bytes.fromhex(change['patched']);need(len(before)==len(after)==4 and data[offset:offset+4]==before,'Speed field drift');need(a['start']+156<=offset<offset+4<=a['end'],'Speed outside record');need(struct.unpack('<f',after)[0]==1.5*struct.unpack('<f',before)[0],'Speed multiplier drift');need(not any(offset<hi and lo<offset+4 for lo,hi in spans),'Duplicate speed span');new[offset:offset+4]=after;spans.append((offset,offset+4))
 need(old.paac_layout.read_layout(new)==old.paac_layout.read_layout(data),'Unrelated chart structure changed')
 need(all(x==y or any(lo<=i<hi for lo,hi in spans) for i,(x,y) in enumerate(zip(data,new))),'Unrelated motion bytes changed')
 return bytes(new),spans

def main():
 OUT.mkdir(parents=True,exist_ok=True);report={'version':'0.3.0','game_build':2976,'game_source_written':False,'outputs':[]}
 def add(path,data,changes):
  p=OUT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);report['outputs'].append({'path':path,'sha256':sha(data),'size':len(data),'changes':changes})
 path=next(old.ASSETS.rglob('m0004_ride_dragon_lower.paac'));spec=json.loads((MOD/'src/speed-both-2976.json').read_text('utf8'));data,spans=speed_patch(old.verified_asset(path),spec);add(path.relative_to(old.ASSETS).as_posix(),data,{'ratio':1.5,'fields':len(spans),'action_indices':[a['index'] for a in spec['actions']]})
 body,rows=old.table('characterinfo');result=bytearray(body);changes=[]
 def change(key,off,row,rel,expected,value,field):
  need(struct.unpack_from('<q',row,rel)[0]==expected,'Character field drift: '+field);struct.pack_into('<q',result,off+rel,value);changes.append({'key':key,'relative_offset':rel,'width':8,'from':expected,'to':value,'field':field})
 _,off,row=old.keyed('characterinfo',1000799);need(row==(MOD/'research/native-2976/characterinfo-1000799.bin').read_bytes(),'Dragon baseline changed')
 for rel,expected,value,field in [(169,3600,1,'callMercenaryCoolTime'),(177,600,2147483647,'callMercenarySpawnDuration'),(2983,200,1000000000,'HP regen')]:change(1000799,off,row,rel,expected,value,field)
 _,off,row=old.keyed('characterinfo',1004233);need(row==(MOD/'research/merge-0.2.0/characterinfo-1004233.bin').read_bytes(),'Wyvern baseline changed');need(row[8:26]==b'Riding_Wyvern_1000','Adult Wyvern identity changed')
 change(1004233,off,row,190,300,1,'callMercenaryCoolTime');change(1004233,off,row,198,0,2147483647,'callMercenarySpawnDuration')
 levels=json.loads((MOD.parents[1]/'mods/飞龙存档解锁/research/native-2976/CHARACTER-LEVEL-CANDIDATES.json').read_text('utf8'));need(len(levels)==1,'Native level evidence changed')
 for stage in levels[0]['entries']:
  pos,count,width=stage['arrays'][3];need(width==40 and count==16,'Native regen array shape changed');maximum,minimum,regen,initial,red=struct.unpack_from('<5q',row,pos);need(maximum==initial=={1:600000,2:900000,3:1200000}[stage['level']] and minimum==regen==red==0,'Native HP slot changed');change(1004233,off,row,pos+16,0,1000000000,'HP regen stage '+str(stage['level']))
 ranges=sorted((next(x[1] for x in rows if x[0]==c['key'])+c['relative_offset'],next(x[1] for x in rows if x[0]==c['key'])+c['relative_offset']+8) for c in changes)
 need(all(x==y or any(lo<=i<hi for lo,hi in ranges) for i,(x,y) in enumerate(zip(body,result))),'Unrelated characters changed')
 add('gamedata/binarystaticinfo__/bin/characterinfo.staticinfobody',bytes(result),changes)
 # Shared stamina restore already covers both mounts; preserve the previous bytes.
 path='gamedata/binarystaticinfo__/bin/skill.staticinfobody';baseline=json.loads((MOD/'build/assets-0.1.0-2976/BUILD.json').read_text('utf8'));expected=next(x['sha256'] for x in baseline['outputs'] if x['path']==path);data=(MOD/'build/assets-0.1.0-2976'/path).read_bytes();need(sha(data)==expected,'Shared stamina restore drift');add(path,data,{'shared_stamina_restore_preserved':True})
 (OUT.parent/'DATA-BUILD.json').write_text(json.dumps(report,indent=2),'utf8');print(json.dumps({'speed_fields':len(spans),'character_changes':len(changes),'outputs':len(report['outputs'])}))
if __name__=='__main__':main()
