"""Stop raw hardware hits at 64 in an owned finite-batch fixture."""
import json
from pathlib import Path
import re
import subprocess
import time
from bounded_debugger import run_session

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
stem = 'hit_budget_' + str(time.time_ns())
out = folder / (stem + '.out')
with out.open('w') as output:
    target = subprocess.Popen([str(ROOT / 'build/hot_trace_fixture.exe')], cwd=folder,
                              stdout=output, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(0.3)
        # Budget check precedes any filter. Disable all breakpoints immediately
        # inside CDB, without waiting for Python to consume stdout.
        setup = ('r @$t0=0; ba0 e 1 hot_trace_fixture!HotPoint "'
                 'r @$t0=@$t0+1; .if (@$t0 >= 0x40) {'
                 'bd *; .echo RAW_HIT_COUNT; r @$t0; .echo TRACE_BUDGET_END; gc'
                 '} .else {gc}"')
        report = run_session(target.pid, setup, folder, stem, 3)
        log = Path(report['log']).read_text(encoding='utf-8')
        hits = re.findall(r'^RAW_HIT_COUNT\s+\$t0=([0-9a-f`]+)', log, re.M)
        time.sleep(0.3)
        report['raw_hits'] = [int(hit.replace('`', ''), 16) for hit in hits]
        report['batch_completed'] = 'BATCH_US' in out.read_text()
        report['passed'] = (report['raw_hits'] == [64] and report['batch_completed']
                            and report['clean_detach'] and target.poll() is None
                            and report['stop_reason'] == 'hit_budget')
    finally:
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
(folder / 'hit_budget_test.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
assert report['passed']
