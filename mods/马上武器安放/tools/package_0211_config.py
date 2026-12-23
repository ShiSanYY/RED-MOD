"""Configuration-only revision of the verified configuration packager."""
from pathlib import Path
M=Path(__file__).resolve().parents[1]
s=(M/'tools/package_0210_config.py').read_text('utf8')
s=s.replace("old=M/'build/0.2.9';out=M/'build/0.2.10'","old=M/'build/0.2.10';out=M/'build/0.2.11'")
s=s.replace('old/\'source/MaShangWuQiAnFang.ini\'','old/\'MaShangWuQiAnFang.ini\'')
s=s.replace("research=M/'research/forward-4cm-0.2.10'","research=M/'research/tilt-height-0.2.11'")
s=s.replace("assert abs(float(after['forwardmeters'])-float(before['forwardmeters'])-.04)<1e-9\nassert {k:v for k,v in before.items() if k!='forwardmeters'}=={k:v for k,v in after.items() if k!='forwardmeters'}",
"assert abs(float(after['heightmeters'])-float(before['heightmeters'])-.04)<1e-9\nassert after['forwardtiltdegrees']=='8' and before['forwardtiltdegrees']=='15'\nassert {k:v for k,v in before.items() if k not in ('heightmeters','forwardtiltdegrees')}=={k:v for k,v in after.items() if k not in ('heightmeters','forwardtiltdegrees')}")
s=s.replace("version='0.2.10'","version='0.2.11'").replace("'version':'0.2.10'","'version':'0.2.11'")
s=s.replace("prior_build='build/0.2.9/BUILD.json'","prior_build='build/0.2.10/BUILD.json'")
s=s.replace('Configuration-only move toward horse head by 0.04m.','Configuration-only tilt 15 to 8 degrees and height +0.04m; previous forward +0.04m retained.')
s=s.replace('马上武器安放 0.2.10 位置配置更新','马上武器安放 0.2.11 倾斜与高度配置更新')
s=s.replace('仅将0.2.9位置朝马头前移4厘米：ForwardMeters=-0.023 → 0.017米。','保留先前朝马头前移4厘米：ForwardMeters=0.017米；整体升高4厘米：HeightMeters=1.694 → 1.734米。')
s=s.replace('左侧0.163米、高度1.694米不变；前后倾斜15度、侧向倾斜-14.4度、刀面旋转6.4度不变。','前后倾斜15 → 8度；左侧0.163米、侧向倾斜-14.4度、刀面旋转6.4度保持。')
s=s.replace('请将Placement下ForwardMeters改为0.017后重新挂载并重启。','请确认Placement下ForwardMeters=0.017、HeightMeters=1.734、ForwardTiltDegrees=8，再重新挂载并重启。')
s=s.replace('唯一参数变化','两项参数变化').replace('单一参数变化','两项参数变化')
s=s.replace('改回ForwardMeters=-0.023','改回HeightMeters=1.694、ForwardTiltDegrees=15')
s=s.replace("build_record='build/0.2.10/BUILD.json'","build_record='build/0.2.11/BUILD.json'")
s=s.replace('马上武器安放-0.2.10-2850-DMM.zip','马上武器安放-0.2.11-2850-DMM.zip')
exec(compile(s,str(Path(__file__)),'exec'))
