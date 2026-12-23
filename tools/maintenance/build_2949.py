"""Adapt existing build/regression entry points into isolated 2949 outputs."""
from audit_2949 import *
from prepare_2949 import VERSIONS
import re,subprocess,os

def main():
    mapping=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
    oldmap=json.loads((ROOT/'research/update-2944/relocation-evidence.json').read_text('utf8'))
    mapping.pop('0x3f35098',None)
    oldmap.pop('0x3e44328',None) # Action-name hash, never a code relocation.
    legacy={k:{'new':mapping.get(v['new'],{}).get('new',v['new'])} for k,v in oldmap.items()}
    save(OUT/'legacy-test-map.json',legacy)
    for mod in sys.argv[1:]:
        base=ROOT/'mods'/mod;out=base/'build/game-2949';out.mkdir(parents=True,exist_ok=True)
        before,after=VERSIONS[mod]
        if mod in ('滑翔弓模型闪现修复','提灯按需显示'):
            origin=ROOT/'tools/maintenance/build_visibility_2944.py';text=origin.read_text('utf8')
            text=text.replace('ROOT=Path(__file__).resolve().parents[2]','ROOT=Path('+repr(str(ROOT))+')')
            text=text.replace("main(sys.argv[1] if len(sys.argv)>1 else None)",'main('+repr(mod)+')')
        elif mod=='无限生存与风雨项链零冷却':
            origin=base/'tools/build_horse_stamina.py';text=origin.read_text('utf8')
            text=text.replace("MOD=Path(__file__).resolve().parents[1]",'MOD=Path('+repr(str(base))+')')
            text=text.replace("src/horse-stamina-1.0.8","src/game-2949").replace("build/horse-stamina-1.0.8","build/game-2949")
            target=base/'tests/game-2949';target.mkdir(parents=True,exist_ok=True)
            for p in (base/'tests/horse-stamina-1.0.8').glob('*'):
                if p.is_file():
                    s=p.read_text('utf8');s=re.sub(r'\b0x([0-9a-fA-F]{5,8})(?=[uUlL]*\b)',lambda m:mapping.get(hex(int(m[1],16)),{}).get('new',m[0]),s)
                    (target/p.name).write_text(s,encoding='utf8')
            text=text.replace('tests/horse-stamina-1.0.8','tests/game-2949')
        elif mod=='劲法颜色调整':
            # The established component builder uses a distinct unmodified hook dependency.
            origin=base/'tools/build_core.ps1';text=origin.read_text('utf8')
            text=text.replace('$modRoot=Split-Path -Parent $PSScriptRoot',"$modRoot='"+str(base)+"'")
            text=text.replace("'build/phantom-component'","'build/game-2949'")
            text=text.replace("(Join-Path $modRoot 'src')","(Join-Path $modRoot 'src/game-2949')")
            text=text.replace("'src/phantom_runtime.cpp'","'src/game-2949/phantom_runtime.cpp'")
            # Put isolated headers ahead of the legacy vendor include directory.
            text=text.replace("'-I',$vendor,'-I',(Join-Path $modRoot 'src/game-2949')","'-I',(Join-Path $modRoot 'src/game-2949'),'-I',$vendor")
            path=out/'build.ps1';path.write_text(text,encoding='utf-8-sig')
            result=subprocess.run(['pwsh','-NoProfile','-ExecutionPolicy','Bypass','-File',str(path)],cwd=ROOT)
            if result.returncode:raise RuntimeError(mod+' build failed')
            continue
        else:
            origin=base/'tools/build_2944.py';text=origin.read_text('utf8')
            text=text.replace('MOD=Path(__file__).resolve().parents[1]','MOD=Path('+repr(str(base))+')')
            text=text.replace('ROOT = Path(__file__).resolve().parents[1]','ROOT = Path('+repr(str(base))+')')
        text=text.replace('game-2944','game-2949').replace('update-2944/relocation-evidence.json','update-2949/legacy-test-map.json')
        text=text.replace('1.0.0.2944','1.0.0.2949').replace("'version':'"+before+"'","'version':'"+after+"'")
        if mod=='提灯按需显示':text=text.replace("'1.0.5' if name", "'1.0.6' if name")
        if mod=='滑翔弓模型闪现修复':text=text.replace("else '1.0.2'","else '1.0.3'")
        path=out/'build.py';path.write_text(text,encoding='utf8')
        env=os.environ.copy();env['PYTHONUTF8']='1'
        print('BUILD',mod,flush=True)
        result=subprocess.run([sys.executable,str(path)],cwd=ROOT,env=env)
        if result.returncode:raise RuntimeError(mod+' build failed')

if __name__=='__main__':main()
