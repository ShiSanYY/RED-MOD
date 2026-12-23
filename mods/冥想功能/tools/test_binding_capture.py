"""Exact dual-breakpoint capture body against owned fixture, never game."""
import json
from pathlib import Path
import subprocess
import time
import argparse
from bounded_debugger import run_session
from one_shot_animation_setup import binding_capture_body, assignment_capture_body
parser=argparse.ArgumentParser()
parser.add_argument('--assignment',action='store_true')
args=parser.parse_args()
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'research/debugger'
stem=('assignment_fixture_' if args.assignment else 'binding_fixture_')+str(time.time_ns())
out=folder/(stem+'.out')
with out.open('w') as output:
    target=subprocess.Popen([str(ROOT/'build/binding_fixture.exe')],cwd=folder,
        stdout=output,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(.3)
        body=assignment_capture_body() if args.assignment else binding_capture_body()
        setup='; '.join(f'ba{i} e 1 binding_fixture!BindingPoint+{offset} "{body}"'
                        for i,offset in enumerate((3,4)))
        report=run_session(target.pid,setup,folder,stem,2,autonomous_cleanup=True)
        log=Path(report['log']).read_text(encoding='utf-8')
        before=out.read_text();time.sleep(.3);after=out.read_text()
        payload_ok=('ASSIGN_VTABLE' in log and 'ASSIGN_REQUEST' in log and '42 49 4e 44' in log) if args.assignment else ('FIXTURE_BINDING_RESOURCE' in log and '42 49 4e 44' in log)
        report['passed']=(report['clean_detach'] and target.poll() is None and before!=after
            and log.splitlines().count('TRACE_HIT')==1 and payload_ok
            and report['stop_reason']=='capture')
    finally:
        if target.poll() is None:target.terminate()
        target.wait(timeout=5)
(folder/('assignment_capture_test.json' if args.assignment else 'binding_capture_test.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
assert report['passed']
