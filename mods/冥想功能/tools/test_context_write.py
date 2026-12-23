"""Own-process data watchpoint test; never attaches to the game."""
import json
from pathlib import Path
import subprocess
import time
import argparse
from bounded_debugger import run_session
from one_shot_context_setup import context_setup, record_id_setup

parser = argparse.ArgumentParser()
parser.add_argument('--record-id', action='store_true')
args = parser.parse_args()
setup = record_id_setup if args.record_id else context_setup

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT/'research/debugger'
stem = ('record_id_fixture_' if args.record_id else 'context_write_fixture_') + str(time.time_ns())
out = folder/(stem + '.out')
for invalid in (0, 0x10001, 0x800000000000, 'fixture!value'):
    try:
        setup(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid address accepted')
with out.open('w') as output:
    target = subprocess.Popen([str(ROOT/'build/context_write_fixture.exe')], cwd=folder,
        stdout=output, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(.3)
        address = int(out.read_text().splitlines()[0].split()[1], 16)
        report = run_session(target.pid, setup(address), folder, stem, 3,
                             autonomous_cleanup=True)
        log = Path(report['log']).read_text(encoding='utf-8')
        before = out.read_text(); time.sleep(.3); after = out.read_text()
        report['hit_count'] = log.splitlines().count('TRACE_HIT')
        report['passed'] = (report['clean_detach'] and target.poll() is None and before != after
            and report['hit_count'] == 1 and '22222222' in log
            and ('RECORD_CALLERS' if args.record_id else 'CONTEXT_CALLERS') in log.splitlines()
            and report['stop_reason'] == 'capture')
    finally:
        if target.poll() is None:
            target.terminate()
        target.wait(timeout=5)
(folder/('record_id_write_test.json' if args.record_id else 'context_write_test.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
assert report['passed']
