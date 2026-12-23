from pathlib import Path
import json,shutil,hashlib,zipfile
m=Path('mods/马上武器安放').resolve();out=m/'build/0.2.0';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['src','tests','tools']:
 shutil.copytree(m/name,out/'source'/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(m/'MaShangWuQiAnFang.ini',out/'source/MaShangWuQiAnFang.ini')
shutil.copyfile(m.parents[1]/'tools/maintenance/repackage_pinyin.py',out/'source/repackage_pinyin.py')
readme='''# 马上武器安放（MaShangWuQiAnFang）

## 当前测试版：0.2.0 / 游戏构建1.0.0.2850

仅克里夫：骑马时，背部双手副剑及剑鞘竖放到马自身**左侧**脖根、马鞍前方，剑柄朝上；剑拔出后归手，鞘留马侧；收回归鞘，下马恢复原版背负。主武器和盾牌显示不处理。

骑乘副武器的两段拔刀/收刀动画替换为当前构建的克里夫单手剑腰间对应动画。只覆盖两个`cd_prh_lswd`骑乘资源；不替换马下、攻击或其他主角的专用资源，不改共享动作图与装备切换事件。

**0.2.0尚未游戏验收。** 0.1.0用户确认完全无效，原因是误把骑乘编号低位当作对象数组位置。PID9552实际目标在槽3、旧代码取槽2；已改为有界完整编号匹配，保留代次、角色、马、模型身份保护。

## 安装测试

安装包：`build/test-delivery/马上武器安放-0.2.0-2850-DMM.zip`，旁边为SHA256校验。

1. 自行退出游戏，在DMM停用旧0.1.0。
2. 导入整个新ZIP，**同时启用MaShangWuQiAnFang的ASI和Resources资源组件**，重新挂载并启动游戏。
3. 克里夫收起副武器上马，检查左侧位置、竖直方向；骑行转向，再拔出/收回副武器、下马，检查剑鞘保留和恢复。
4. 特别检查拔收时手与剑是否同步、有无卡顿或角色位置异常。原副武器装备事件时机保留，而腰间动作长度不同，这一衔接尚未实测。

ASI和INI必须同名同目录。`LeftMeters=0.50`、`ForwardMeters=0.65`、`HeightMeters=1.85`分别表示马左侧、前方、剑柄相对马根高度（米），修改后重启。旧RightMeters设置已改为LeftMeters。

撤销：DMM同时禁用ASI和Resources，重新挂载并重启。不支持运行中热卸载。助手不自动部署游戏源目录。

## 验证与限制

- 24万帧状态/恢复、1000轮下马、多朝向左侧坐标、替换实例及未知改写拒绝通过。
- 新增对象表乱序回归；PID9552修复版C++只读读取及真实快照回放通过。0.2.0复用同一对象查找逻辑，位置改左。
- 两个加载顺序共2万帧真实MidHook回调、游戏原函数一次、参数/标志/返回地址与卸钩还原通过。错误宿主拒绝通过。
- 九个当前正式包SHA/CRC/INI、46入口复核通过；本Mod仍使用0xa55e61/9字节和0xa55fce/7字节，无新增动画钩子。两个PAA路径与九包无重叠。
- 两个动画输出与当前游戏原生单手剑供体逐字节相同；ZIP/SHA/Manifest和ASI-INI命名通过。
- 游戏已经由用户退出，本轮未做当前加载顺序/初始化日志复测。第三方完整钩子及同资源替换兼容仍未知；其他腰间安放/动画Mod可能覆盖同路径。
- 跟随马根，不跟随脖子骨骼摆动；不同马具和剑长可能需要校准。仅支持已识别双手副剑、剑鞘和标准局部偏移。游戏位置、动画同步、组合效果均待验收。

## 维护资料

源码`src/`，本版封存`build/0.2.0/source/`，采样及资源映射`research/draw-stow-left/`。运行日志`research/runtime/MaShangWuQiAnFang.jsonl`每5秒记录版本、资格拒绝和安放计数；计数增加不等于视觉通过。

资源提取只读游戏PAMT/PAZ，先复制选定切片至本Mod后解码。公共依赖复用冥想的只读解析器和Python环境、项目统一SafetyHook/补丁协调器；统一封装入口为`tools/maintenance/repackage_pinyin.py --test-mod 马上武器安放`。封装器新增严格校验的Resources子树支持，旧纯ASI测试包路径保留；七项混合包与非法路径/清单回归通过。
'''
(m/'README.md').write_text(readme,encoding='utf8')
p=m/'research/draw-stow-left/README.md';s=p.read_text('utf8');s+='''
## 0.2.0离线解析与实施

RESOLVED-STATES.json以实测128字节状态配置在当前PAAC中的唯一匹配，确认骑乘副剑拔出=ride_weapon_twohandsword_upper、资源cd_prh_lswd...weapon_out，收回=ride_upper、资源cd_prh_lswd...weapon_in。ACTION-HEADERS.json按结构解析确认源动作长度1.9333/2.1667秒，单手供体为1.3333/1.8667秒。保存的状态与当前资源足以构建这两项对应替换，不再要求用户补采同一动作。

采取公开同游戏安放方案的局部PAA替换方式，仅两项当前克里夫骑乘资源。输出为原生swd供体字节，不改PAAC/事件/条件；避免搬用旧游戏构建的整份动作图。手剑同步和动作长度差异仍须游戏验收。ANIMATION-020.json保存源、供体、SHA与九包资源无冲突记录。左侧ASI、乱序对象查找回归、真实双加载顺序、只读样本回放及七项封装器回归均通过；没有运行新ASI、没有游戏验收。
''';p.write_text(s,encoding='utf8')
# Verify current delivery before retiring old/fixture install ZIPs.
package=m/'build/test-delivery/马上武器安放-0.2.0-2850-DMM.zip';assert package.with_suffix('.zip.sha256').read_text('utf8').split()[0]==sha(package)
with zipfile.ZipFile(package) as z:assert z.testzip() is None and len(z.namelist())==7
keep={package,package.with_suffix('.zip.sha256')};removed=[]
for p in (m/'build').rglob('*.zip'):
 if p==package or '-DMM.zip' not in p.name:continue
 assert p.resolve().is_relative_to(m/'build');removed.append({'path':str(p.relative_to(m)),'sha256':sha(p)});p.unlink();check=p.with_suffix('.zip.sha256')
 if check.exists():assert check.resolve().is_relative_to(m/'build');check.unlink()
(m/'research/draw-stow-left/CLEANUP-020.json').write_text(json.dumps({'kept':str(package.relative_to(m)),'removed':removed},ensure_ascii=False,indent=2),encoding='utf8')
p=m.parents[1]/'AGENTS.md';s=p.read_text('utf8');entry='\n- 2026-09-15 马上武器安放0.2.0测试包：修复0.1.0误用骑乘ID作数组下标，按用户新要求改马左侧；用当前游戏克里夫单手剑原生PAA替换两段骑乘副剑拔收，马下/攻击/其他主角专用资源不改。采样配置唯一匹配解析确认副剑资源；供体长度较短，原装备事件保留，手剑同步及游戏组合待验收。24万帧状态、双加载顺序2万帧、真实只读回放、九包46入口/两资源无重叠、七项封装及ZIP/SHA通过。统一测试封装器扩展受校验Resources子树，正式九包未改。当前测试包位于build/test-delivery，仅0.2.0与校验，旧安装包校验后清理，源代码/二进制和诊断保留。游戏未运行，未部署/写进程/源目录/存档，未启动或退出游戏。见`mods/马上武器安放/README.md`。\n';s=s.replace('## 长期记录\n','## 长期记录\n'+entry,1);p.write_text(s,encoding='utf8')
print('7 entries verified; archived current source; removed',len(removed),'old/fixture install ZIPs')
