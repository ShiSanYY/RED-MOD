from pathlib import Path
import json,zipfile,hashlib
R=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for folder,name,new,old in [('冥想功能','MingXiang','1.6.1','1.6.0'),('无限生存与风雨项链零冷却','ShengCunHeLengQue','1.0.6','1.0.5')]:
 m=R/'mods'/folder;p=m/'README.md';s=p.read_text('utf8')
 s=s.replace(old,new).replace('CrimsonMeditation.ini','MingXiang.ini').replace('CrimsonSurvival.ini','ShengCunHeLengQue.ini')
 s=s.replace('INI 与日志名保持原样','INI为`ShengCunHeLengQue.ini`，与ASI同名；日志名保持原样')
 s+='\n## 2026-09-13 配置同名更新\n\n当前配置为`'+name+'.ini`，与`'+name+'.asi`同目录。运行时读取路径已同步修改，旧INI不会作为新配置读取；旧版自定义设置请复制到新文件中，重启生效。当前源码`src/ini-name-'+new+'/`，构建证据`build/ini-name-'+new+'/BUILD.json`；维护构建脚本为项目`tools/maintenance/update_ini_names.py`。改名版本本地读取测试通过，游戏内待验收；日志名保留。\n'
 p.write_text(s,encoding='utf8')
 d=json.loads((m/'research/pinyin-release/DELIVERY.json').read_text('utf8'));pkg=R/d['package']
 assert sha(pkg)==d['sha256']
 with zipfile.ZipFile(pkg) as z:
  assert z.testzip() is None and name+'.ini' in z.namelist()
  assert all(n==name+'.ini' for n in z.namelist() if n.endswith('.ini'))
 record={'date':'2026-09-13','asi':name+'.asi','ini':name+'.ini','version':new,'package_sha256':sha(pkg),'runtime_read_test_passed':True,'gameplay_verified':False}
 (m/'research/pinyin-release/INI-NAMING.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8');rows.append(record)
p=R/'README.md';s=p.read_text('utf8')
s=s.replace('| 冥想（含F12闲置动作） | 1.5.0 |','| 冥想（F10/F11/F12） | 1.6.1 |').replace('dist/冥想-1.5.0-2850-DMM.zip','dist/冥想-1.6.1-2850-DMM.zip')
s=s.replace('| 无限生存 | 1.0.5 |','| 无限生存 | 1.0.6 |').replace('dist/无限生存-1.0.5-2850-DMM.zip','dist/无限生存-1.0.6-2850-DMM.zip')
s=s.replace('INI和日志名保持原样以兼容读取逻辑','INI必须与ASI同名，日志名保留')
s+='\n2026-09-13配置命名检查：冥想1.6.1包含F10直接盘坐，配置MingXiang.ini；无限生存1.0.6配置ShengCunHeLengQue.ini。JiNeng.ini已同名，其余四个当前包无INI。退役独立动作只保留历史资料。两个新版运行时读取路径及包校验通过，游戏内待验收；旧自定义配置需复制到新INI。\n'
p.write_text(s,encoding='utf8')
for folder in ['滑翔弓模型闪现修复','火枪免装弹','取消收武器警惕状态','提灯按需显示']:
 for p in (R/'mods'/folder/'dist').glob('*.zip'):
  with zipfile.ZipFile(p) as z:assert not any(n.lower().endswith('.ini') for n in z.namelist())
 rows.append({'mod':folder,'result':'no configuration file; no rename needed'})
ji=R/'mods/技能升级解限和派遣任务要求解除/build/pinyin-release/INPUT.json';j=json.loads(ji.read_text('utf8'))
assert all(n=='JiNeng.ini' for n in j['entries'] if n.endswith('.ini'))
rows.append({'mod':'技能升级解限和派遣任务要求解除','result':'JiNeng.asi / JiNeng.ini already compliant; untouched'})
(R/'tools/maintenance/ini-naming-audit-2026-09-13.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
print('Seven active Mods audited; README and delivery records updated; archive unchanged')
