from pathlib import Path
import shutil
M=Path(__file__).resolve().parents[1];old=M/'src/star-only-0.3.4';new=M/'src/star-only-0.3.5'
if not new.exists():shutil.copytree(old,new)
p=new/'game/damage_policy.h';t=p.read_text('utf8');assert '/50' in t and 'delta*50' in t;t=t.replace('/50','/100').replace('delta*50','delta*100');p.write_text(t,'utf8')
p=new/'game/damage.cpp';t=p.read_text('utf8').replace('DeepstarDamage50','DeepstarDamage100').replace('multiplier=50','multiplier=100');p.write_text(t,'utf8')
p=new/'version.h';p.write_text(p.read_text('utf8').replace('0.3.4-star-only-test','0.3.5-star-only-test'),'utf8')
p=new/'HeiLong2.ini';p.write_text(p.read_text('utf8').replace('0.3.4','0.3.5'),'utf8')
# Immutable old build remains in maintenance. New output starts with resource inputs only.
B=M/'build/star-only-0.3.5-2976';B.mkdir(exist_ok=True);shutil.copytree(M/'build/star-only-0.3.4-2976/assets',B/'assets',dirs_exist_ok=True);shutil.copyfile(M/'build/star-only-0.3.4-2976/ASSET-BUILD.json',B/'ASSET-BUILD.json')
D=M/'research/star-only-0.3.5';D.mkdir(exist_ok=True)
for name in ['DAMAGE-OBSERVED.json','COMPATIBILITY.json']:shutil.copyfile(M/'research/star-only-0.3.4'/name,D/name)
for name in ['build_star_only.py','verify_star_only_resources.py','package_star_only.py']:
 p=M/'tools'/name;t=p.read_text('utf-8-sig').replace('0.3.4','0.3.5');
 if name=='package_star_only.py':t=t.replace('50倍','100倍')
 p.write_text(t,'utf8')
p=M/'tests/star_only_abi11_fixture.cpp';t=p.read_text('utf8').replace('out==-650','out==-1300').replace('out==-50','out==-100');p.write_text(t,'utf8')
p=M/'tests/star_only_policy_tests.cpp';t=p.read_text('utf8').replace('out==d*50','out==d*100').replace('HP x50','HP x100');p.write_text(t,'utf8')
p=M/'README.md';t=p.read_text('utf-8-sig').replace('0.3.4','0.3.5').replace('50倍攻击伤害','100倍攻击伤害').replace('仅将倍率资格收窄至1000799','将倍率资格收窄至1000799并改为100倍');t=t.replace('深暗之星火球命中活敌2次，间隔5秒后持续吐息命中约2秒','深暗之星先只用火球命中活敌2次，等待10秒，再只用持续吐息命中约2秒');t=t.replace('完整原生输入、依赖','100倍溢出拒绝与原生转发独立回归；现有调用参数尚无已证实的火球／吐息类型标识，不能根据频率或伤害数值猜测。固定先火球、后吐息的两个时间窗口可分别检测命中倍率。\n\n完整原生输入、依赖');p.write_text(t,'utf8')
p=M/'research/UPDATE-GUIDE.md';t=p.read_text('utf8');t=t.replace('0.3.4','0.3.5',1).replace('src/star-only-0.3.4','src/star-only-0.3.5').replace('research/star-only-0.3.4','research/star-only-0.3.5');t=t.replace('用户撤销飞龙全部Mod修改，范围以README为准。','用户撤销飞龙全部Mod修改，并将深暗之星伤害改为100倍，范围以README为准。');p.write_text(t,'utf8')
p=M.parents[1]/'AGENTS.md';t=p.read_text('utf8');t=t.replace('## 需求分析与实施方式\n','## 需求分析与实施方式\n\n- 2026-10-09 用户进一步指定：黑龙2仅深暗之星伤害改为100倍；要求分别检测火球和吐息触发。现有日志无已证实攻击类型，不按数值／频率猜测，采用固定分开命中时间窗口验收；此前双坐骑50倍要求对当前新版作废。\n',1);p.write_text(t,'utf8')
