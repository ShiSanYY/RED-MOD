"""Two hardware breakpoints and debugger-local identity; own fixture only."""
import json
import subprocess
import time
from pathlib import Path
from bounded_debugger import run_session
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'research/debugger'
stem='lifecycle_fixture_'+str(time.time_ns())
beat=folder/(stem+'.beat')
target=subprocess.Popen([str(ROOT/'build/lifecycle_fixture.exe'),str(beat)],cwd=folder,
                        creationflags=subprocess.CREATE_NO_WINDOW)
try:
    time.sleep(.3)
    setup=('r @$t0=0; ba0 e 1 lifecycle_fixture!StageBegin "r @$t0=@rcx; bd 0; .echo EVENT_SUBMIT_SEEN; gc"; '
           'ba1 e 1 lifecycle_fixture!StageEnd ".if ((@$t0 != 0) & (@rcx == @$t0)) { .echo EVENT_EXIT_CANDIDATE; bd 1; be 2; gc } .else { gc }"; '
           'ba2 e 1 lifecycle_fixture!StageAfter ".if ((@$t0 != 0) & (@rcx == @$t0)) { .echo EVENT_AFTER; bd *; .echo TRACE_CAPTURE_END; gc } .else { gc }"; bd 2')
    report=run_session(target.pid,setup,folder,stem,3)
    before=beat.read_text(); time.sleep(.5); after=beat.read_text()
    lines=Path(report['log']).read_text().splitlines()
    report['passed']=(report['clean_detach'] and target.poll() is None and before!=after
                      and 'EVENT_SUBMIT_SEEN' in lines and 'EVENT_EXIT_CANDIDATE' in lines
                      and lines.index('EVENT_SUBMIT_SEEN')<lines.index('EVENT_EXIT_CANDIDATE')
                      and 'EVENT_AFTER' in lines
                      and lines.index('EVENT_EXIT_CANDIDATE')<lines.index('EVENT_AFTER')
                      and report['stop_reason']=='capture')
    (folder/'lifecycle_fixture.json').write_text(json.dumps(report,indent=2))
    (folder/'lifecycle_three_stage_fixture.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if not report['passed']: raise SystemExit(1)
finally:
    if target.poll() is None: target.terminate()
    target.wait(timeout=5)
