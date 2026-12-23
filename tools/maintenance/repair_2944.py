"""Package the four locally validated fixes without deploying them."""
from release_2944 import ROOT,OUT,sha,save
import json,zipfile
SPECS=[
 ('冥想功能','冥想','MingXiang','1.7.16','1.7.17','修正落叶过滤模块遗漏的旧版相对调用字节校验；扩展校验至.inl及具名地址，保留原有保护。现场日志确认旧版在该处拒绝初始化，新版仍需游戏验证。'),
 ('马上武器安放','马上武器安放','MaShangWuQiAnFang','0.2.16','0.2.17','改用本次正常位置记录的固定骨骼局部基准，不再以上马后首次动画帧自行校准。保留位置、角度、骨骼跟随、拔收与渐显。2万帧检查证明不同初始姿态及对象重建后，同一当前姿态得到相同位置；游戏内多次上马及其他马型待验收。'),
 ('取消收武器警惕状态','取消收武器警戒','QuXiaoJingJieZhuangTai','1.0.3','1.0.4','新版条件缓存可绕过旧返回点，钩子移至条件求值函数；原版正常计算和缓存读取都执行完后，仅修改已核对的11项动作条件返回值。共享缓存保留原版值。七参数真实钩子夹具与作用域回归通过，游戏移动效果待验收。'),
 ('提灯按需显示','提灯按需隐藏','TiDengYinCang','1.0.2','1.0.3','腰部隐藏时增加停用提灯自身fire1/fire2火苗特效，举起时恢复原启用状态；不再沿用旧版“火焰不变”行为。使用原生组件开关，不停止挂点骨骼，不按帧重复重启特效；排除聚光灯和其它特效。1000次切换及异常对象夹具通过；当前火苗名称链与视觉效果仍需游戏运行验证。')]
def main(specs=SPECS,evidence="fixes-2944",report="FIXES-DELIVERY.json"):
 from validate_2944_semantics import main as semantic_gate
 semantic_gate()
 guards=json.loads((OUT/'GUARD-CHECKS.json').read_text('utf8'));assert not guards['errors'] and len(guards['checks'])>=119
 hooks=json.loads((OUT/'HOOK-RANGES.json').read_text('utf8'));assert len(hooks['hooks'])==50 and not hooks['overlaps']
 results=[]
 for folder,title,stem,oldver,version,detail in specs:
  m=ROOT/'mods'/folder;build=m/'build/game-2944';rec=json.loads((build/'BUILD.json').read_text('utf8'))
  assert rec['version']==version and rec['game_build']=='1.0.0.2944'
  binary=(build/(stem+'.asi')).read_bytes();assert sha(binary)==rec['asi_sha256']
  old=m/'dist'/f'{title}-{oldver}-2944-DMM.zip';assert old.exists()
  assert sha(old.read_bytes())==old.with_suffix('.zip.sha256').read_text('utf8').split()[0]
  with zipfile.ZipFile(old) as z:
   assert z.testzip() is None;entries={n:z.read(n) for n in z.namelist()}
  original=dict(entries);baseline=m/('build/baseline-'+oldver)/'payload';baseline.mkdir(exist_ok=True)
  for n,b in original.items():
   p=baseline/n;assert p.resolve().is_relative_to(baseline.resolve());p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  entries[stem+'.asi']=binary
  for n in ['Resources/manifest.json','Resources/modinfo.json']:
   if n in entries:
    data=json.loads(entries[n]);data['version']=version
    if 'description' in data:data['description']=title+' '+version+' 配套资源，内容沿用前版；本次修正ASI安放基准。'
    entries[n]=json.dumps(data,ensure_ascii=False,indent=2).encode('utf8')
  text=f'{title} {version} / 游戏1.0.0.2944\n\n{detail}\n\n本地构建与回归通过；新版未完成游戏验收。原配置数值不变。\n\n安装：关闭游戏，在DMM停用旧版，导入本ZIP，仅启用一份。有Resources时一并挂载，再启动游戏。\n撤销：DMM禁用、重新挂载并重启，不热卸载。\n\n其它功能与限制见附带历史说明，本页变更覆盖其中旧行为描述。\n助手未部署、写游戏进程/源目录/存档、启动或退出游戏。\n'
  entries['使用说明.txt']=text.encode('utf-8-sig')
  for n,b in entries.items():
   if n.endswith('.ini'):assert n==stem+'.ini' and b==original[n]
   if n.startswith('Resources/files/'):assert b==original[n]
  target=m/'dist'/f'{title}-{version}-2944-DMM.zip'
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
   for n,b in sorted(entries.items()):
    info=zipfile.ZipInfo(n,(2026,9,18,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
  with zipfile.ZipFile(target) as z:assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==entries
  check=target.with_suffix('.zip.sha256');digest=sha(target.read_bytes());check.write_text(f'{digest}  {target.name}\n',encoding='utf8');assert check.read_text('utf8').split()[0]==digest
  record={'version':version,'previous_version':oldver,'package':str(target.relative_to(ROOT)),'sha256':digest,'entries':{n:sha(b) for n,b in entries.items()},'detail':detail,'local_checks_passed':True,'gameplay_verified':False,'deployed':False}
  save(m/'research'/evidence/'DELIVERY.json',record)
  save(m/'research'/evidence/'SOURCE-HASHES.json',{str(p.relative_to(m)):sha(p.read_bytes()) for p in (m/'src/game-2944').rglob('*') if p.is_file()})
  results.append((m,old,target,check,record))
 for m,old,target,check,record in results:
  removed=[]
  for p in (old,old.with_suffix('.zip.sha256')):
   assert p.resolve().is_relative_to((m/'dist').resolve());removed.append({'path':str(p.relative_to(m)),'sha256':sha(p.read_bytes())});p.unlink()
  save(m/'research'/evidence/'CLEANUP.json',removed)
 save(OUT/report,[r for m,o,t,c,r in results]);print(f'{len(results)} repair packages verified; old packages removed after all passed. Gameplay pending.')
