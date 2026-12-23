"""Bind final ASIs to source hashes, preserving separate regression evidence."""
from audit_2949 import *
from prepare_2949 import VERSIONS
sys.path.insert(0,str(ROOT/'tools/patch-coordination'))
from build_updates import run,flags,COMMON

STEMS={'滑翔弓模型闪现修复':'GongMoXingXiuFu','火枪免装弹':'HuoQiangMianZhuangDan','冥想功能':'MingXiang','取消收武器警惕状态':'QuXiaoJingJieZhuangTai','提灯按需显示':'TiDengYinCang','无限生存与风雨项链零冷却':'ShengCunHeLengQue','猫猫':'MaoMao','技能升级解限和派遣任务要求解除':'JiNeng','马上武器安放':'MaShangWuQiAnFang','比吉奥内模型替换':'BiJiAoNeiTiHuan','劲法颜色调整':'JinFaYanSe'}

def main():
    for mod,stem in STEMS.items():
        m=ROOT/'mods'/mod;src=m/'src/game-2949';out=m/'build/game-2949';record=json.loads((out/'BUILD.json').read_text('utf-8-sig'))
        if mod not in ('冥想功能','取消收武器警惕状态'):
            dep=COMMON/('survival' if mod=='无限生存与风雨项链零冷却' else 'standard');objects=[dep/'hook.obj',COMMON/'zydis.obj']
            if mod in ('提灯按需显示','滑翔弓模型闪现修复'):
                dep=m/'build/patch-coordination-1.0.1/dependency';objects=[dep/'hook.obj',dep.parent/'zydis.obj']
            if mod=='火枪免装弹':dep=m/'build/patch-coordination-1.0.2/dependency';objects=[dep/'hook.obj',dep.parent/'zydis.obj']
            if mod=='技能升级解限和派遣任务要求解除':dep=m/'build/dependency';objects=[dep/'hook.obj',dep/'zydis.obj']
            if mod=='马上武器安放':dep=m/'build/0.2.9/dependency';objects=[dep/'hook.obj',dep/'zydis.obj']
            if mod=='劲法颜色调整':dep=ROOT/'mods/冥想功能/research/third_party/safetyhook-0.6.9';objects=[out/'safetyhook.obj',out/'zydis.obj']
            extra=['-DSURVIVAL_DMM'] if mod=='无限生存与风雨项链零冷却' else []
            run(flags(dep,src)+extra+['-shared',*[src/e for e in SPECS[mod][1]],*objects,'-lbcrypt','-luser32','-o',out/(stem+'.asi')],out,'final-compile-asi')
        record.update(version=VERSIONS[mod][1],game_build='1.0.0.2949',game_sha256=NEW_HASH,asi_sha256=sha((out/(stem+'.asi')).read_bytes()),source_hashes={str(p.relative_to(src)):sha(p.read_bytes()) for p in src.rglob('*') if p.is_file()},gameplay_verified=False,deployed=False)
        save(out/'BUILD.json',record)
        print(mod,record['version'],record['asi_sha256'],flush=True)

if __name__=='__main__':main()
