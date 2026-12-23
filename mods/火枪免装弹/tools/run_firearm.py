"""Interactive local launcher for the tested build; closing it expires the lease within five minutes."""
import argparse
import json
import msvcrt
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode=True
import load_trial_v3 as trial

ROOT=Path(__file__).resolve().parents[1]
STOP=trial.BUILD/'launcher.stop'
LOCK=trial.BUILD/'launcher.lock'

def command(option):
    subprocess.run([sys.executable,'-B',str(ROOT/'tools/load_trial_v3.py'),option],check=True,cwd=ROOT)

def main():
    p=argparse.ArgumentParser();p.add_argument('--stop',action='store_true');a=p.parse_args()
    if a.stop:
        STOP.write_text('stop',encoding='ascii')
        game=trial.find_game()
        if game and any(m['path'].resolve()==trial.loader.DLL.resolve() for m in trial.loader.modules(game[0])):
            command('--stop')
        print('已关闭免装弹。游戏保持运行。',flush=True)
        return
    with LOCK.open('a+b') as lock:
        lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('免装弹控制窗口已经打开，请使用现有窗口。')
        STOP.unlink(missing_ok=True)
        game=trial.find_game()
        if not game:raise RuntimeError('请先启动游戏并进入存档，再开启免装弹。')
        validation=json.loads((trial.BUILD/'GAME_VALIDATION.json').read_text(encoding='utf-8'))
        if validation.get('dll_sha256')!=trial.loader.sha(trial.loader.DLL):raise RuntimeError('构建已变化，需要重新验证。')
        mapped=trial.loader.modules(game[0])
        if not any(m['path'].resolve()==trial.loader.DLL.resolve() for m in mapped):
            offset=trial.LOG.stat().st_size if trial.LOG.exists() else 0
            command('--load')
            for _ in range(100):
                tail=trial.LOG.read_bytes()[offset:].decode('utf-8') if trial.LOG.exists() else ''
                if 'ready_passthrough' in tail:break
                time.sleep(.1)
            else:raise RuntimeError('候选没有就绪，未开启免装弹。')
        armed=False
        try:
            command('--skip');armed=True
            print('免装弹已开启。保持此窗口打开；按 Ctrl+C 或双击“关闭免装弹”即可关闭。',flush=True)
            deadline=time.monotonic()+240
            while not STOP.exists():
                if trial.find_game()!=game:break
                if time.monotonic()>=deadline:
                    command('--skip');deadline=time.monotonic()+240
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            if armed and trial.find_game()==game:command('--stop')
            print('控制已结束；未退出游戏。',flush=True)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('未能完成操作：'+str(exc),flush=True)
        raise SystemExit(1)
