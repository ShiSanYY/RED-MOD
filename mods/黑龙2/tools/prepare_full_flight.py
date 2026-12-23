from pathlib import Path
import shutil,json,struct,hashlib,sys
M=Path(__file__).resolve().parents[1];S=M/'src/full-flight-0.3.6';B=M/'build/full-flight-0.3.6-2976';D=M/'research/full-flight-0.3.6';B.mkdir(exist_ok=True);D.mkdir(exist_ok=True)
if not S.exists():shutil.copytree(M/'src/star-only-0.3.5',S)
p=S/'core/mod.cpp';t=p.read_text('utf8');assert 's.zones=s.abyss=s.town=s.stays=false;' in t;t=t.replace('    s.zones=s.abyss=s.town=s.stays=false; // no global mount edits, even with existing INI\n','');t=t.replace('[scope] Deepstar only; global patches and shared takeoff disabled','[scope] Deepstar-only damage/speed/endurance; four shared flight features authorized');p.write_text(t,'utf8')
p=S/'version.h';p.write_text(p.read_text('utf8').replace('0.3.5-star-only-test','0.3.6-full-flight-test'),'utf8')
p=S/'HeiLong2.ini';t=p.read_text('utf8').replace('0.3.5','0.3.6').replace('; Deepstar only; shared/global options are forcibly disabled.','; Deepstar-only speed/damage/endurance; four shared flight features enabled with user authorization.')
for k in ['NoFlyZones','AbyssSummon','TownFlight','BlackstarStays']:t=t.replace(k+'=0',k+'=1')
p.write_text(t,'utf8')
shutil.copytree(M/'build/star-only-0.3.5-2976/assets',B/'assets',dirs_exist_ok=True);a=json.loads((M/'build/star-only-0.3.5-2976/ASSET-BUILD.json').read_text('utf8'));sys.path.insert(0,str(M/'tools'));import build_assets as old
path='actionchart/bin__/loweraction/2_mon/m0004_ride_dragon_lower.paac';native=old.verified_asset(old.ASSETS/path);new=bytearray(native);spec=json.loads((M/'src/speed-both-2976.json').read_text('utf8'));selected=[]
for action in spec['actions']:
 if '/cd_m0004_00_dragon/cd_m0004_00_dragon/' not in action['clip']:continue
 for c in action['changes']:
  off=c['offset'];original=bytes.fromhex(c['original']);assert native[off:off+4]==original;patched=struct.pack('<f',struct.unpack('<f',original)[0]*2);new[off:off+4]=patched;c['patched']=patched.hex()
 selected.append(action)
(B/'assets'/path).write_bytes(new)
for r in a['resources']:
 if r['path']==path:r.update(sha256=hashlib.sha256(new).hexdigest(),origin='native Dragon-only conventional flight/dive speed x2')
a.update(version='0.3.6',speed_ratio=2,speed_actions=selected,shared_four_flight_features_authorized=True);(B/'ASSET-BUILD.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),'utf8')
# Keep original native-driven flight fixture; only ceiling scope remains Dragon-only.
t=(M/'tests/expanded_flight_fixture.cpp').read_text('utf8');t=t.replace('check(v==(i<2&&mode=="custom"?2100.0f:FLT_MAX)','check(v==(i==1?1350.0f:(i==0&&mode=="custom"?2100.0f:FLT_MAX))');(M/'tests/full_flight_fixture.cpp').write_text(t,'utf8')
t=(M/'tools/build_star_only.py').read_text('utf8').replace('src/star-only-0.3.5','src/full-flight-0.3.6').replace('build/star-only-0.3.5-2976','build/full-flight-0.3.6-2976');lo=t.index('# Saved native table fixtures');hi=t.index('common=flags',lo);t=t[:lo]+t[hi:];t=t.replace("M/'tests/star_only_flight_fixture.cpp'","M/'tests/full_flight_fixture.cpp'");t=t.replace("['default','custom','disabled','bad_config','protected_settings','bad_loader','bad_damage_byte','wrong_row','extra_ceiling','stale_record','missing_table']","['default','custom','disabled','bad_config','protected_settings','bad_byte','bad_caller','already_patched','bad_loader','bad_damage_byte','wrong_row','extra_ceiling','stale_record','missing_table']");t=t.replace("'version':'0.3.5'","'version':'0.3.6'");(M/'tools/build_full_flight.py').write_text(t,'utf8')
t=(M/'tools/verify_star_only_resources.py').read_text('utf8').replace('star-only-0.3.5','full-flight-0.3.6').replace("bytes.fromhex(c['patched'] if dragon else c['original'])","(struct.pack('<f',struct.unpack('<f',bytes.fromhex(c['original']))[0]*2) if dragon else bytes.fromhex(c['original']))");t=t.replace("compat['new_version']='0.3.5'","compat['new_version']='0.3.6'").replace("compat['global_flight_and_takeoff_sites_not_installed']=True","compat['global_flight_and_takeoff_sites_restored_with_explicit_user_authorization']=True");(M/'tools/verify_full_flight_resources.py').write_text(t,'utf8')
(D/'SCOPE.json').write_text(json.dumps({'user_scope_change':'这一部分影响到飞龙也没关系，只要保证深暗之星也可以受到影响即可','four_shared_features':['NoFlyZones','AbyssSummon','TownFlight','BlackstarStays'],'deepstar_speed_ratio':2,'deepstar_damage_multiplier':100,'wyvern_speed_skin_endurance_damage_restored':False,'shared_stamina_patch_restored':False,'scoped_prototype_abandoned':'research/scoped-flight-0.3.6 is exploratory only; no prototype hooks used','gameplay_pending':True},ensure_ascii=False,indent=2),'utf8')
print('Prepared 0.3.6 shared flight + Deepstar speed x2')
