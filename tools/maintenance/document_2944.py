"""Record current-build scope and maintain the older implementation notes."""
from release_2944 import *
DETAILS={
 '滑翔弓模型闪现修复':'调整帧钩子位置及覆盖长度；新版生产读取器已读取当前背部模型。隐藏/恢复策略保持。',
 '火枪免装弹':'迁移动画时钟入口和叶节点识别。核对地面8个、骑乘1个装填动作的编号、动画路径及原生时序；不替换动作资源。',
 '冥想功能':'迁移时间、天气、输入、演出、篝火及装备接口；修正新版环境管理器和菜单服务字段。保留1.7.15的双剑位置、角度和插入比例。骑乘时装备父链和演出变换受保护拒绝，下马场景待复核。',
 '取消收武器警惕状态':'迁移条件叶返回入口、保存寄存器和栈位置。按新版条件操作码重建11个精确动作条件证据；保留收武器状态的原范围。',
 '提灯按需显示':'迁移帧钩子，保留举起显示/放下隐藏；生产读取器已读取当前提灯。原版灯光、火焰不变。',
 '无限生存与风雨项链零冷却':'迁移8个入口、角色类型及全局地址。当前角色20项资源读取、风雨项链装备识别通过；项链行3659仍对应1001182。',
 '猫猫':'迁移装备与物品API、类型及物品全局表。当前猫、已有符咒及客户端/服务端配对读取通过，符咒稳定键1003929未变；临时符咒跨读档/重启来源恢复仍未实现。',
 '技能升级解限和派遣任务要求解除':'按稳定技能/知识键重新定位595项设置及4项元素条件；技能2069、条件10798、知识6713行。174项升级目标与原上限保留，当前生产读取器599项校验通过。',
 '马上武器安放':'迁移四个帧/挂点钩子与骨骼接口。新版骑乘现场骨骼46读取通过；保留0.2.15的左0.177/前0.093/高1.734米和11.6/-14.2/4.6度。在新版原版动作表上重新应用两项骑乘动作修改，其余动作及共享表不变。',
 '比吉奥内模型替换':'迁移六个钩子及手持调用点。以新版15566条记录、2630个分组的原版模型表为基础，仅追加39条私有记录，保留全部新版原版数据；私有模型及图标沿用原版交付资产。'}
def main():
 hooks=json.loads((OUT/'HOOK-RANGES.json').read_text('utf8'))['hooks']
 for folder,title,stem,version in RELEASES:
  m=ROOT/'mods'/folder;research=m/'research/update-2944';build=m/'build/game-2944';rec=json.loads((build/'BUILD.json').read_text('utf8'))
  logs={p.name:sha(p.read_bytes()) for p in build.glob('*.log')}
  save(research/'VALIDATION.json',{'version':version,'build':'1.0.0.2944','asi_sha256':rec['asi_sha256'],'logs':logs,'hook_ranges':[h for h in hooks if h['mod']==folder],'gameplay_verified':False,'deployed':False,'pending':'meditation dismounted reader; final release gate' if folder=='冥想功能' else 'gameplay and full combination acceptance'})
  text=f'# {title}：2944适配记录\n\n源码：`src/game-2944/`；构建：`build/game-2944/`；版本：{version}。\n\n{DETAILS[folder]}\n\n已完成项目内编译与相关策略、状态机、钩子/宿主拒绝回归；具体结果保存在构建日志及VALIDATION.json，不将夹具测试记为游戏实测。所有进程检查仅使用读取权限。\n\n十个Mod共50个代码入口无保守16字节范围重叠，当前清洁进程对应入口均为原字节。冥想使用独立时钟虚表槽，火枪使用函数入口；双加载顺序本地回归通过。未测试所有第三方Mod和实际游戏组合。\n\n安装包仍待统一交付检查。安装时在DMM停用旧版，导入2944包，仅启用一份后挂载并自行重启。撤销时禁用、重新挂载并重启，不热卸载。助手未部署或写游戏目录、游戏进程、存档，未启动或退出游戏。\n'
  (research/'README.md').write_text(text,encoding='utf8')
  p=m/'README.md';previous=p.read_text('utf-8-sig')
  marker='<!-- UPDATE-2944 -->';end='<!-- /UPDATE-2944 -->'
  if marker in previous:previous=previous.split(end,1)[1].lstrip()
  prefix=f'{marker}\n当前适配工作：**游戏1.0.0.2944 / Mod {version}**。新版源码、编译及本地回归已完成，安装包尚未交付；原2850包不可用于2944。\n\n{DETAILS[folder]}\n\n新版游戏内效果和组合待验收。详见[2944适配记录](research/update-2944/README.md)。下方旧版本记录保留用于维护，不代表新版已验收。\n{end}\n\n'
  p.write_text(prefix+previous,encoding='utf8')
 print('Updated ten Mod maintenance records; no gameplay acceptance claimed.')
if __name__=='__main__':main()
