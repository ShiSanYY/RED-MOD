"""Fixed project observer loader; no arbitrary DLL or game animation command."""
import argparse
import json
import subprocess
import time
import load_native_trial as loader
from probe_playback_clock import open_session
from probe_running_game import Reader


def code_preflight(pid):
    game, _ = open_session()
    if game[0] != pid:
        raise ValueError('Game process changed')
    expected = {
        0x26112a0: '405741574883ec288b4108488bfa4c8bf985c00f842301000048896c244883e8',
    }
    reader = Reader(*game[:3])
    try:
        for rva, prefix in expected.items():
            if reader.read(game[1]+rva, 32) != bytes.fromhex(prefix):
                raise ValueError(f'Original function prefix changed at {rva:x}; no load')
        return {'pristine_sites': [hex(rva) for rva in expected], 'bytes_read': reader.bytes_read}
    finally:
        reader.close()


def configure():
    loader.TRIAL = loader.ROOT / 'build/sequence-completion-observer'
    loader.DLL = loader.TRIAL / 'SequenceCompletion.dll'
    loader.FIXTURE = loader.TRIAL / 'native_dll_host.exe'


def self_test():
    path = loader.TRIAL / 'SequenceCompletion.jsonl'
    offset = path.stat().st_size if path.exists() else 0
    child = subprocess.Popen([str(loader.FIXTURE)], cwd=loader.TRIAL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        report = loader.run(child.pid, load=True, fixture=True)
        deadline = time.monotonic() + 5
        tail = ''
        while time.monotonic() < deadline:
            if path.exists():
                with path.open('rb') as f:
                    f.seek(offset)
                    tail = f.read().decode('ascii')
            if 'unsupported_host_or_code' in tail:
                break
            time.sleep(.1)
        if report['result'] != 'module_mapped' or 'unsupported_host_or_code' not in tail or 'ready_passthrough' in tail:
            raise ValueError('Owned host was not rejected before hook installation')
        report.update(self_test='passed', hook_installed=False, log=tail)
        return report
    finally:
        child.wait(timeout=20)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int)
    parser.add_argument('--load', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    configure()
    if args.self_test:
        if args.pid or args.load:
            parser.error('Do not combine self-test and game arguments')
        report = self_test()
    else:
        if not args.pid:
            parser.error('Explicit PID required')
        preflight = code_preflight(args.pid)
        report = loader.run(args.pid, args.load)
        report['code_preflight'] = preflight
    path = loader.TRIAL / ('loader-' + str(time.time_ns()) + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(path), **report}, indent=2))


