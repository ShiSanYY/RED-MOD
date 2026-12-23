"""Fixed passive camera input observer. Default only verifies, never starts recording."""
import argparse
import json
import subprocess
import time
import load_native_trial as loader
from probe_playback_clock import open_session
from probe_running_game import Reader

PREFIXES = {0x1126730: "4c8944241855535641564157488d6c24c94881eca000000080b9e4010000004d"}


def configure():
    loader.TRIAL = loader.ROOT / 'build/camera-input-observer'
    loader.DLL = loader.TRIAL / 'CameraInputObserver.dll'
    loader.FIXTURE = loader.TRIAL / 'native_dll_host.exe'


def code_preflight(pid):
    game, _ = open_session()
    if game[0] != pid:
        raise ValueError('Game process changed')
    reader = Reader(*game[:3])
    try:
        for rva, prefix in PREFIXES.items():
            if reader.read(game[1] + rva, 32) != bytes.fromhex(prefix):
                raise ValueError(f'Camera input site {rva:x} changed; do not layer hooks')
        return {'pristine_sites': [hex(rva) for rva in PREFIXES], 'bytes_read': reader.bytes_read}
    finally:
        reader.close()


def self_test():
    path = loader.TRIAL / 'CameraInputObserver.jsonl'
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
            raise ValueError('Owned wrong host was not rejected before hooks')
        report.update(self_test='passed', hook_installed=False, log=tail)
        return report
    finally:
        child.wait(timeout=20)


def main():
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


if __name__ == '__main__':
    main()
