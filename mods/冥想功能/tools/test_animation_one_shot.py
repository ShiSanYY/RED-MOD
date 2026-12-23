"""One-shot register observation with autonomous detach on our hot fixture."""
import json
from pathlib import Path
import subprocess
import time
from bounded_debugger import run_session
from one_shot_animation_setup import one_shot_setup

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
stem = 'animation_one_shot_' + str(time.time_ns())
out = folder / (stem + '.out')
with out.open('w') as output:
    target = subprocess.Popen([str(ROOT / 'build/hot_trace_fixture.exe')], cwd=folder,
                              stdout=output, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(0.3)
        report = run_session(target.pid, one_shot_setup('hot_trace_fixture!HotPoint'),
                             folder, stem, 3, autonomous_cleanup=True)
        log = Path(report['log']).read_text(encoding='utf-8').splitlines()
        time.sleep(0.3)
        report['hit_count'] = log.count('TRACE_HIT')
        report['passed'] = (report['hit_count'] == 1 and report['clean_detach']
                            and report['stop_reason'] == 'capture' and target.poll() is None
                            and 'BATCH_US' in out.read_text())
    finally:
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
(folder / 'animation_one_shot_test.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
assert report['passed']
