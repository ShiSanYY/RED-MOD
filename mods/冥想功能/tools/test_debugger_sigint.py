"""Inject SIGINT at a real owned-fixture session's ARMED marker."""
import json
from pathlib import Path
import signal
import subprocess
import time
from unittest.mock import patch
import bounded_debugger as debugger
from trace_output_buffer import TraceOutputBuffer

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
reports = []
for repeated in (False, True):
    stem = 'sigint_fixture_' + str(time.time_ns())
    beat = folder / (stem + '.beat')
    original_handler = signal.getsignal(signal.SIGINT)

    class InterruptBuffer(TraceOutputBuffer):
        def get(self, timeout):
            line = super().get(timeout)
            if line.strip() == 'TRACE_ARMED':
                signal.raise_signal(signal.SIGINT)
            if repeated and line.strip() == 'TRACE_STOP_READY':
                signal.raise_signal(signal.SIGINT)
            return line

    with (folder / (stem + '.out')).open('w') as output:
        target = subprocess.Popen([str(ROOT / 'build/trace_fixture.exe'), str(beat)],
                                  cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(0.3)
            with patch.object(debugger, 'TraceOutputBuffer', InterruptBuffer):
                report = debugger.run_session(target.pid, '', folder, stem, 3)
            before = beat.read_text()
            time.sleep(0.5)
            after = beat.read_text()
            report['repeated_during_cleanup'] = repeated
            report['handler_restored'] = signal.getsignal(signal.SIGINT) == original_handler
            report['passed'] = (report['stop_reason'] == 'sigint' and report['sigint_received']
                                and report['clean_detach'] and report['handler_restored']
                                and target.poll() is None and before != after)
            reports.append(report)
        finally:
            if target.poll() is None:
                target.terminate()  # Only the fixture this test created.
            target.wait(timeout=5)
(folder / 'sigint_tests.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
print(json.dumps(reports, indent=2))
assert all(report['passed'] for report in reports)
