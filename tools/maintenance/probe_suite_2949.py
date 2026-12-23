"""Run only reviewed external read-only readers and record their results."""
from audit_2949 import *
import subprocess
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game

def main():
    assert sha(NEW.read_bytes())==NEW_HASH
    g=find_game();assert g;pid,base,size,path=g
    commands={
      '滑翔弓模型闪现修复':['reader_host.exe',str(pid),hex(base)],
      '提灯按需显示':['reader_host.exe',str(pid),hex(base)],
      '技能升级解限和派遣任务要求解除':['reader_host.exe',str(pid),hex(base)],
      '猫猫':['probe.exe'],
    }
    results={}
    for mod,args in commands.items():
        exe=ROOT/'mods'/mod/'build/game-2949'/args[0]
        r=subprocess.run([str(exe),*args[1:]],capture_output=True,timeout=30)
        row={'pid':pid,'exit_code':r.returncode,'stdout':r.stdout.decode('utf8','replace'),'stderr':r.stderr.decode('utf8','replace'),'reader_sha256':sha(exe.read_bytes()),'game_writes':False}
        save(ROOT/'mods'/mod/'research/update-2949/LIVE-READER.json',row);results[mod]=row
        print(mod,row['exit_code'],row['stdout'].strip(),row['stderr'].strip(),flush=True)
    save(OUT/'LIVE-READERS.json',results)

if __name__=='__main__':main()
