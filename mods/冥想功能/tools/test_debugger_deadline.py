"""Validate hit, no-hit timeout and cancellation against our fixture only."""
import json
from pathlib import Path
import subprocess
import time
from bounded_debugger import run_session

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT/'research/debugger'
    reports = []
    for mode in ('hit', 'deadline', 'cancel'):
        stamp = str(time.time_ns())
        beat = folder / ('heartbeat_' + stamp + '.txt')
        with (folder / ('fixture_' + stamp + '.out')).open('w') as output:
            target = subprocess.Popen([str(ROOT/'build/trace_fixture.exe'), beat.name], cwd=folder,
                                      stdout=output, stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                time.sleep(0.3)
                body = '.echo TRACE_HIT; r rcx,rdx; k 3; bd *; .echo TRACE_CAPTURE_END; gc'
                # The never-true condition deliberately leaves the breakpoint
                # armed while testing deadline/cancellation cleanup.
                expected_argument = '0x13572468' if mode == 'hit' else '0'
                body = '.if (@rcx == ' + expected_argument + ') { ' + body + ' } .else { gc }'
                setup = 'ba e 1 trace_fixture!TracePoint "' + body + '"'
                report = run_session(target.pid, setup, folder, 'fixture_'+mode+'_'+stamp, 2,
                                     cancel_after=0.5 if mode == 'cancel' else None)
                before = beat.read_text()
                time.sleep(0.5)
                after = beat.read_text()
                report['mode'] = mode
                report['heartbeat_before'] = before.strip()
                report['heartbeat_after'] = after.strip()
                report['target_alive'] = target.poll() is None
                expected = ('TRACE_HIT' in report['markers']) if mode == 'hit' else (report['stop_reason'] == mode and 'TRACE_HIT' not in report['markers'])
                report['passed'] = report['clean_detach'] and report['target_alive'] and before != after and expected
                reports.append(report)
            finally:
                # Only the fixture created by this test is terminated.
                if target.poll() is None: target.terminate()
                target.wait(timeout=5)
    (folder/'deadline_tests.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
    print(json.dumps(reports, indent=2))
    if not all(r['passed'] for r in reports): raise SystemExit(1)


if __name__ == '__main__': main()
