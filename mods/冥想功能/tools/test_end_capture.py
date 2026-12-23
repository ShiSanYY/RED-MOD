"""Verify each exact end-notification observation body on an owned process."""
import json
from pathlib import Path
import subprocess
import time
from bounded_debugger import run_session
from one_shot_animation_setup import end_capture_body

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / 'research/debugger'
reports = []
for register in ('rbx', 'rsi'):
    stem = 'end_fixture_' + register + '_' + str(time.time_ns())
    out = folder / (stem + '.out')
    with out.open('w') as output:
        target = subprocess.Popen([str(ROOT / 'build/end_capture_fixture.exe')], cwd=folder,
            stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(.3)
            symbol = 'EndPoint' + register.capitalize()
            body = end_capture_body(register)
            # Two sites share the body; first raw hit must disable both.
            setup = '; '.join(f'ba{i} e 1 end_capture_fixture!{symbol}+{offset} "{body}"'
                              for i, offset in enumerate((4, 5)))
            report = run_session(target.pid, setup, folder, stem, 2, autonomous_cleanup=True)
            log = Path(report['log']).read_text(encoding='utf-8')
            before = out.read_text()
            time.sleep(.3)
            after = out.read_text()
            report['register'] = register
            report['passed'] = (report['clean_detach'] and target.poll() is None and before != after
                and log.splitlines().count('TRACE_HIT') == 1 and report['stop_reason'] == 'capture'
                and 'FIXTURE_END_RESOURCE' in log and '45 4e 44 43' in log
                and '78 56 34 12' in log and 'END_OWNER' in log and 'END_STACK' in log)
            reports.append(report)
        finally:
            if target.poll() is None:
                target.terminate()
            target.wait(timeout=5)
(folder / 'end_capture_test.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
print(json.dumps(reports, indent=2))
assert all(report['passed'] for report in reports)
