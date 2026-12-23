"""Inject a log write error after arming; operate only on our fixture."""
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch
from bounded_debugger import run_session

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
stem = 'runtime_log_failure_' + str(time.time_ns())
beat = folder / (stem + '.beat')
original_open = Path.open
phase = sys.argv[1] if len(sys.argv) > 1 else 'write'
assert phase in {'write', 'flush'}

class FaultLog:
    def __init__(self, file):
        self.file = file
        self.triggered = False
        self.armed = False
    def write(self, line):
        if line.strip() == 'TRACE_ARMED':
            self.armed = True
            if phase == 'write':
                self.triggered = True
                raise OSError('Injected disk write failure after attach')
        return self.file.write(line)
    def flush(self):
        if self.armed and phase == 'flush':
            self.triggered = True
            raise OSError('Injected disk flush failure after attach')
        return self.file.flush()
    def close(self):
        self.file.close()
        if self.armed and phase == 'flush':
            raise OSError('Injected disk close failure')
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.close()

faults = []
def controlled_open(path, *args, **kwargs):
    file = original_open(path, *args, **kwargs)
    if path == folder / (stem + '.log'):
        file = FaultLog(file)
        faults.append(file)
    return file

with (folder / (stem + '.out')).open('w') as output:
    target = subprocess.Popen([str(ROOT / 'build/trace_fixture.exe'), str(beat)],
                              cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(0.3)
        with patch.object(Path, 'open', controlled_open):
            report = run_session(target.pid, '', folder, stem, 3)
        before = beat.read_text()
        time.sleep(0.5)
        after = beat.read_text()
        report['passed'] = (len(faults) == 1 and faults[0].triggered
                            and report['stop_reason'] == 'log_failure'
                            and report['clean_detach'] and target.poll() is None
                            and before != after and 'TRACE_STOP_READY' in report['markers'])
        report['failure_phase'] = phase
        if phase == 'flush':
            report['passed'] = report['passed'] and 'log_close_error' in report
    finally:
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
(folder / ('runtime_log_' + phase + '_failure_test.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
assert report['passed']
