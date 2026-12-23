"""Compare identical 2000-call batches in our own executable only."""
import json
from pathlib import Path
import re
import subprocess
import time
from bounded_debugger import run_session

ROOT = Path(__file__).resolve().parents[1]

def main():
    folder = ROOT / 'research/debugger'
    reports = []
    for filtered in (False, True):
        stem = 'hot_fixture_' + str(time.time_ns())
        with (folder / (stem + '.out')).open('w') as output:
            target = subprocess.Popen([str(ROOT / 'build/hot_trace_fixture.exe')],
                                      cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                time.sleep(0.3)
                setup = 'r @$t0=0; '
                if filtered:
                    # Count every raw hit, including the deliberately false filter.
                    # Finite fixture batch bounds this experiment to 2000 hits.
                    setup += ('ba0 e 1 hot_trace_fixture!HotPoint "r @$t0=@$t0+1; '
                              '.if (@rcx == 0) {.echo UNEXPECTED_MATCH; gc} .else {gc}"; ')
                setup += ('ba1 e 1 hot_trace_fixture!BatchDone "'
                          '.echo BATCH_MEASUREMENT; r rcx; r @$t0; '
                          'bd *; .echo TRACE_CAPTURE_END; gc"')
                report = run_session(target.pid, setup, folder, stem, 5)
                log = Path(report['log']).read_text(encoding='utf-8')
                raw = re.findall(r'^BATCH_MEASUREMENT\s+rcx=([0-9a-f`]+)\s+\$t0=([0-9a-f`]+)', log, re.M)
                matches = [(int(us.replace('`', ''), 16), int(hits.replace('`', ''), 16)) for us, hits in raw]
                report['filtered_hot_breakpoint'] = filtered
                report['measurements'] = matches
                report['target_alive_after'] = target.poll() is None
                report['passed'] = (report['clean_detach'] and report['target_alive_after']
                                    and report['stop_reason'] == 'capture' and len(matches) == 1
                                    and int(matches[0][1]) == (2000 if filtered else 0))
                reports.append(report)
            finally:
                if target.poll() is None:
                    target.terminate()  # Only the fixture we created.
                target.wait(timeout=5)
    (folder / 'hot_breakpoint_tests.json').write_text(json.dumps(reports, indent=2), encoding='utf-8')
    print(json.dumps(reports, indent=2))
    if not all(r['passed'] for r in reports):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
