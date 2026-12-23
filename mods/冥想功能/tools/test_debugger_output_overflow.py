"""Inject output overflow during a real session on our own fixture only."""
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
import bounded_debugger as debugger
from trace_output_buffer import TraceOutputBuffer

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
stem = 'output_overflow_' + str(time.time_ns())
beat = folder / (stem + '.beat')

class FloodBuffer(TraceOutputBuffer):
    def put(self, line):
        with self.condition:
            super().put(line)
            if line.strip() == 'TRACE_ARMED':
                for i in range(4096):
                    super().put('Injected flood line ' + str(i) + '\n')

with (folder / (stem + '.out')).open('w') as output:
    target = subprocess.Popen([str(ROOT / 'build/trace_fixture.exe'), str(beat)],
                              cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(0.3)
        with patch.object(debugger, 'TraceOutputBuffer', FloodBuffer):
            report = debugger.run_session(target.pid, '', folder, stem, 3)
        before = beat.read_text()
        time.sleep(0.5)
        after = beat.read_text()
        report['passed'] = (report['stop_reason'] == 'output_overflow'
                            and report['dropped_output_chunks'] >= 2048
                            and report['clean_detach'] and target.poll() is None
                            and before != after and 'TRACE_STOP_READY' in report['markers'])
    finally:
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
(folder / 'output_overflow_test.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
assert report['passed']
