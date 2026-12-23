"""CDB owns final detach, including broken pipes. Owned fixture targets only."""
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
import bounded_debugger as debugger

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
reports = []
real_popen = subprocess.Popen

for mode in ('deadline', 'stdin_closed', 'stdout_closed', 'both_closed', 'capture'):
    stem = 'autonomous_' + mode + '_' + str(time.time_ns())
    beat = folder / (stem + '.beat')
    created = []

    class FaultReader:
        def __init__(self, pipe, process):
            self.pipe, self.process, self.break_next = pipe, process, False
        def readline(self, limit):
            if self.break_next:
                self.pipe.close()
                raise OSError('Injected closed CDB stdout')
            line = self.pipe.readline(limit)
            if line.strip() == 'TRACE_ARMED':
                if mode in ('stdin_closed', 'both_closed'):
                    self.process.stdin.close()
                self.break_next = mode in ('stdout_closed', 'both_closed')
            return line

    def launch(*args, **kwargs):
        process = real_popen(*args, **kwargs)
        created.append(process)
        process.stdout = FaultReader(process.stdout, process)
        return process

    with (folder / (stem + '.out')).open('w') as output:
        target = real_popen([str(ROOT / 'build/trace_fixture.exe'), str(beat)],
                            cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(0.3)
            setup = ''
            if mode == 'capture':
                setup = 'ba e 1 trace_fixture!TracePoint "bd *; .echo TRACE_CAPTURE_END; gc"'
            with patch.object(debugger.subprocess, 'Popen', launch):
                report = debugger.run_session(target.pid, setup, folder, stem, 1,
                                              autonomous_cleanup=True)
            before = beat.read_text()
            time.sleep(0.5)
            after = beat.read_text()
            report['mode'] = mode
            report['heartbeat_continues'] = before != after
            report['passed'] = report['clean_detach'] and target.poll() is None and before != after
            reports.append(report)
        finally:
            if target.poll() is None:
                target.terminate()  # Only the test-owned fixture.
            target.wait(timeout=5)
    if not report['passed']:
        break
(folder / 'autonomous_cleanup_tests.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
print(json.dumps(reports, indent=2))
assert len(reports) == 5 and all(r['passed'] for r in reports)
