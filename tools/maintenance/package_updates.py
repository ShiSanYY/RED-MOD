"""Package verified candidates, without deploying anything to the game."""
from audit_update import *
from prepare_simple_updates import NEW_HASH
import zipfile
NAMES={'火枪免装弹':('CrimsonFirearmReload','1.0.1'), '冥想功能':('CrimsonMeditation','1.2.1'),
 '取消收武器警惕状态':('CrimsonSheathedMovement','1.0.1'), '无限生存与风雨项链零冷却':('CrimsonSurvival','1.0.4')}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert sha(NEW.read_bytes())==NEW_HASH
 for name,(product,version) in NAMES.items():
  mod=ROOT/'mods'/name;build=mod/'build/update-2850';research=mod/'research/update-2850'
  asi=build/(product+'.asi');data=asi.read_bytes()
  assert bytes.fromhex(NEW_HASH) in data and bytes.fromhex('4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454') not in data
  pe=pefile.PE(data=data,fast_load=True);assert pe.FILE_HEADER.Machine==0x8664 and pe.FILE_HEADER.Characteristics&0x2000
  live=json.loads((research/'live-code.json').read_text('utf8'));assert live['all_match']
  if name=='冥想功能':
   tests=['sequence_menu_return','native_dance_catalog','scaled_clock','sequence_speed','native_camera_input','meditation_day_clock','sequence_day_adapter','meditation_world_time','sequence_world_adapter','meditation_weather','sequence_weather_adapter','meditation_lantern','sequence_lantern_api','sequence_input_chain','meditation_equipment','meditation_equipment_session','sequence_equipment_api','prepared_sit_pair','repeatable_runtime','native_clip_boundary','native_clip_clock','sequence_ready_claim','release_host','meditation_controls','dance_rotation','configured_input']
   for test in tests:assert (build/(test+'-results.txt')).read_text('utf8').strip(),test
   for test in ['meditation_npc_speed','sequence_npc_adapter','sequence_environment_adapter']:assert (build/(test+'-results.txt')).read_text('utf8').strip()
   assert len(json.loads((build/'portable-load-results.json').read_text('utf8'))['cases'])==12
   readers=json.loads((research/'live-production-readers.json').read_text('utf-8-sig'));assert all(readers[k] for k in ['day_clock','equipment','menu_event'])
   assert json.loads((build/'native-enable-extract.json').read_text('utf8'))['source_sha256']==NEW_HASH
   manifest={'version':version,'game_version':'1.0.0.2850','game_sha256':NEW_HASH,'asi_sha256':sha(data),'cpp_regression_groups':29,'native_setter_fixture':'passed','private_load_cases':12,'live_readers':readers,'default_enter_key':'F11 / 122 / 0x7A','accelerate_key':'Space / 32 / 0x20','gameplay_verified':False,'deployed':False}
   (build/'BUILD.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
  else:
   manifest=json.loads((build/'BUILD.json').read_text('utf-8-sig'));assert manifest['asi_sha256']==sha(data)
  if name=='火枪免装弹':assert json.loads((build/'native_completion_replay.json').read_text('utf8'))['status']=='PASS'
  if name=='无限生存与风雨项链零冷却':assert len(json.loads((build/'REGRESSION.json').read_text('utf-8-sig')))==5
  entries={asi.name:data}
  if name in ['冥想功能','无限生存与风雨项链零冷却']:
   ini=(mod/(product+'.ini')).read_bytes();entries[product+'.ini']=ini
   if name=='冥想功能':assert b'EnterMeditation=0x7A' in ini
   notice=mod/('THIRD_PARTY_NOTICES.txt' if name=='冥想功能' else 'docs/THIRD_PARTY_NOTICES.txt')
   entries['THIRD_PARTY_NOTICES.txt']=notice.read_bytes()
  target=mod/'dist'/f'{product}-{version}-2850-candidate-DMM.zip'
  with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
   for filename,content in entries.items():z.writestr(filename,content)
  with zipfile.ZipFile(target) as z:
   assert z.testzip() is None and set(z.namelist())==set(entries)
   for filename,content in entries.items():assert z.read(filename)==content
  digest=sha(target.read_bytes());target.with_suffix('.zip.sha256').write_text(digest+'  '+target.name+'\n',encoding='ascii')
  report={'package':str(target.relative_to(ROOT)),'sha256':digest,'asi_sha256':sha(data),'entries':list(entries),'version':version,'game_version':'1.0.0.2850','status':'candidate; local/read-only checks passed; gameplay not tested','game_files_written':False,'inputs':[{'path':str(p.relative_to(mod)),'sha256':sha(p.read_bytes())} for p in sorted((mod/'src/game-2850').glob('*')) if p.is_file()]}
  (research/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
  (build/'PUBLISHED.json').write_text(json.dumps({'package':target.name,'sha256':digest,'asi_sha256':sha(data)},indent=2),encoding='utf8')
  print(target.relative_to(ROOT))
if __name__=='__main__':main()
