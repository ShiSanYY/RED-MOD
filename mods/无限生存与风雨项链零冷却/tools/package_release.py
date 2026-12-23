"""Build an external-folder-only Windows package; never deploy to game."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist/无限生存与风雨项链-1.0.0'
OUT.mkdir(parents=True,exist_ok=True)
for name in ['SurvivalResources.dll','SurvivalProtection.dll']:
 shutil.copy2(ROOT/'build/release-1.0.0'/name,OUT/name)
for name in ['Survival.ps1','Launcher.cs']:
 (OUT/name).write_text((ROOT/'src'/name).read_text(encoding='utf-8'),encoding='utf-8-sig')
for chinese,mode in [('启动Mod','Start'),('停用Mod','Stop'),('只读检查','Check')]:
 (OUT/(chinese+'.cmd')).write_text('@echo off\r\n"%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0Survival.ps1" -Mode '+mode+'\r\npause\r\n',encoding='ascii',newline='')
(OUT/'Survival.ini').write_text('''; 1 = enabled, 0 = disabled. Save then run the Start launcher again.
[Features]
InfiniteHealth=1
InfiniteStamina=1
InfiniteSpirit=1
ZeroNecklaceCooldown=1
DrowningProtection=1
InstantDeathProtection=1
''',encoding='ascii')
(OUT/'使用说明.txt').write_text('''无限生存与风雨项链 1.0.0

一、使用方法
1. 将整个文件夹放在游戏目录之外，例如 E:\\RED MOD\\已安装Mod\\无限生存。
   不要复制到 Crimson Desert 游戏目录，不要只移动其中一个文件。
2. 启动游戏并进入可以控制角色的场景，再双击“启动Mod.cmd”。
3. 显示“Mod 已启用，无五分钟限制”后，可以关闭启动器窗口。
4. 每次游戏正常重新启动后，再点击一次“启动Mod.cmd”。无需 Python、编译器或 DMM。

注意：如果某次游戏仍保留旧研发测试模块，启动器会拒绝重复接入。
遇到该提示时，等你下次自行正常重新启动游戏后使用，不要热卸载或覆盖旧模块。
如果提示访问权限不足，以与游戏相同权限运行启动器。

二、功能与默认开关
全部功能默认开启。用记事本打开 Survival.ini，将对应项由 1 改为 0 可关闭：
InfiniteHealth：无限血量
InfiniteStamina：无限耐力
InfiniteSpirit：无限勇气
ZeroNecklaceCooldown：佩戴风雨项链时可立即再次使用
DrowningProtection：呼吸值保护
InstantDeathProtection：已识别即死入口保护
保存后再次点击“启动Mod.cmd”重新读取。恢复为 1 可重新开启。
配置属于两个运行模块共享的设置，无五分钟到期限制。

三、已验证与限制
三项资源及风雨项链连续施放、动作已通过当前角色的游戏内测试。
底层保留游戏计算所需的正数冷却周期，取消实际等待并保持可用次数。
角色识别自动跟随当前控制对象，拒绝无法确认归属的数据。
实际角色切换不可用，按用户要求跳过实测；已做合成切换及故障排除检查。
坠落、溺水和即死按用户要求跳过游戏内验收，不能保证覆盖所有死亡路径。
本版保留呼吸保护和已识别即死入口拦截；剧情强制销毁、特殊死亡路径仍可能绕过。
最终持续版及启动器完成本地检查，未在当前有旧模块的游戏进程中重复加载验收。

仅适配本机 EXE 1.0.0.2760，路径：
E:\\Steam\\steamapps\\common\\Crimson Desert\\bin64\\CrimsonDesert.exe
更新游戏、移动游戏安装位置或更改 Steam 加载器后可能被拒绝，需重新适配。
不保证与修改相同入口的其他 Mod 兼容。运行中更换装备/场景仍建议观察效果。

四、停用与撤销
双击“停用Mod.cmd”停止后续干预，游戏继续运行，不热卸载 DLL。
清掉的本次项链冷却不会重新施加；停用后的新使用恢复原游戏算法。
不再需要时，游戏下次正常退出后删除本文件夹即可；游戏源文件无需恢复。
启动器只在本文件夹的 .runtime 中保存临时编译文件及异常记录。
出现“操作结果未确定”时，不要重试当前进程，等下次正常启动游戏。

五、只读检查
“只读检查.cmd”只检查文件、游戏版本、入口和加载器，不加载或启用 Mod。
源码及研发记录保留在 E:\\RED MOD\\mods\\无限生存与风雨项链零冷却。
''',encoding='utf-8-sig')
shutil.copy2(ROOT/'docs/THIRD_PARTY_NOTICES.txt',OUT/'THIRD_PARTY_NOTICES.txt')
sites=[{'module':'SurvivalResources.dll','rva':r,'bytes':b} for r,b in [('1718140','48895c2408'),('171e613','488b5c2438'),('c4e6a8b','535556574156')]]
sites += [dict(module='SurvivalProtection.dll',rva=s['rva'].removeprefix('0x'),bytes=s['bytes']) for s in json.loads((ROOT/'research/protection_sites.json').read_text())]
names=['SurvivalResources.dll','SurvivalProtection.dll','Launcher.cs','Survival.ps1','启动Mod.cmd','停用Mod.cmd','只读检查.cmd','使用说明.txt','THIRD_PARTY_NOTICES.txt']
manifest={'version':'1.0.0','game_version':'1.0.0.2760','duration':'until_stopped_or_game_exits','validation':{'resources':'user_passed_trial','necklace':'user_passed_trial','character_switch':'simulation_only_user_waived_game_test','death_paths':'user_waived_game_test','release_runtime':'local_checks_only'},'sites':sites,'files':[{'name':n,'sha256':hashlib.sha256((OUT/n).read_bytes()).hexdigest()} for n in names]}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
archive=OUT.parent/(OUT.name+'.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for n in names+['Survival.ini','manifest.json']:z.write(OUT/n,OUT.name+'/'+n)
(ROOT/'build/release-1.0.0/package.json').write_text(json.dumps({'folder':str(OUT),'zip':str(archive),'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(names)+2},ensure_ascii=False,indent=2),encoding='utf-8')
print(str(archive))
