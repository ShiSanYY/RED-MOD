"""Output failures must occur before debugger creation; owned fixture only."""
import json
from pathlib import Path
import subprocess
import time
from unittest.mock import patch
import bounded_debugger as debugger

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
stem = 'output_failure_' + str(time.time_ns())
collision = folder / (stem + '.log')
collision.write_text('preserve-existing-evidence', encoding='utf-8')
reports = []
with (folder / (stem + '.out')).open('w') as output:
    target = subprocess.Popen([str(ROOT / 'build/trace_fixture.exe')], cwd=folder,
                              stdout=output, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(0.3)
        for name, destination, error in (
            ('collision', folder, FileExistsError),
            ('missing_directory', folder / (stem + '_absent'), FileNotFoundError),
        ):
            with patch.object(debugger.subprocess, 'Popen', side_effect=AssertionError('Debugger must not start')) as launch:
                try:
                    debugger.run_session(target.pid, '', destination, stem, 1)
                    raise AssertionError('Expected output creation failure')
                except error:
                    pass
                handle = debugger.K.OpenProcess(0x1fffff, False, target.pid)
                if not handle:
                    raise AssertionError('Fixture handle unavailable')
                try:
                    passed = not launch.called and not debugger.attached(handle) and target.poll() is None
                finally:
                    debugger.K.CloseHandle(handle)
                reports.append({'case': name, 'passed': passed, 'debugger_started': launch.called})
        assert collision.read_text(encoding='utf-8') == 'preserve-existing-evidence'
    finally:
        if target.poll() is None:
            target.terminate()  # Only our fixture.
        target.wait(timeout=5)
(folder / 'output_failure_tests.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
print(json.dumps(reports, indent=2))
assert all(r['passed'] for r in reports)
