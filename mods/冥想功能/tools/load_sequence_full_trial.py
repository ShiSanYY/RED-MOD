"""Fixed full-performance trial loader. Loading only enters passthrough; commands are separate."""
import argparse
import json
import subprocess
import time
import load_native_trial as loader
from probe_playback_clock import open_session
from probe_running_game import Reader


def code_preflight(pid, menu_return=False, sit_handoff=False):
    game, _ = open_session()
    if game[0] != pid:
        raise ValueError('Game process changed')
    mapped=loader.modules(pid)
    blocked={'sequenceobserver.dll','sequencelifecycle.dll','sequencecompletion.dll','sequencestageexit.dll','nativecliptrial.dll'}
    if menu_return:
        blocked.update({'sequencefulltrial.dll', 'menureturnobserver.dll'})
    if any(m['path'].name.lower() in blocked for m in mapped):
        raise ValueError('Old diagnostic modules remain mapped; a normal user restart is required, no hot unload')
    expected = {
        0x33fa6b0: '40535741574883ec40488b99d0000000488bf9c5f829742430c5f8297c242048',
        0x8ec8b20: '48895c2410488974241855574156488d6c24b94881eca00000004889cf31f648',
        0xa20d80: '4c89442418488954241048894c2408555356574154415541564157488dac2438',
        0x1ebf300: 'e91b72c60bcce9561d26ffcc622dd6c583339d2c81fc62ade9283fb2014a0f81',
        0x1f9e0a0: '88542410555356574154415541564157488dac2488f0ffffb878100000e8ce50',
    }
    if menu_return:
        expected.update({
            0x8ebee70: '48895c241048896c2418488974242057415641574883ec304889ce0fb6a96002',
            0x87d7460: '48895c241848896c24208854241056574154415641574883ec30440fb6f24889',
            0x39a890: 'e9cbcb4308962a0f8627b43100294383f80f80e1b469ff6c03540f81ea223efc',
            0x8ebf03c: '488b056da7d6fd488b4828b201488b89c8080000e83bb84df7488b5c2458488b',
        })
    if sit_handoff:
        expected.update({
            0x2cc6f10: '48895c2408574883ec30488b8100020000488bfa488bd94885c0740680781501',
            0x9dc239: 'e8d2ac2e02c5f857c0c5f82ff07675488b8388000000488b4808488b4168488b',
            0x3f7560: '48895c2408488974241048897c241841564883ec200fb602488bf28801488bf9',
            0x40be00: '48895c2410574883ec20488b39488bd9488b0a488d15a6e6510648890b483bca',
            0x404780: '48895c2408574883ec20488bfa488bd9483bd17464488b09483b0a745c4885c9',
            0x384a00: '4883ec28488bc1488b094885c9744648c700000000008079140048895c242074',
            0x38e940: '48895c24104889742418574883ec20488b19488d3567bb5906488bf9483bde74',
        })
    reader = Reader(*game[:3])
    try:
        for rva, prefix in expected.items():
            if reader.read(game[1]+rva, 32) != bytes.fromhex(prefix):
                raise ValueError(f'Original function prefix changed at {rva:x}; no load')
        return {'pristine_sites': [hex(rva) for rva in expected], 'bytes_read': reader.bytes_read}
    finally:
        reader.close()


def configure(menu_return=False, menu_return_v2=False, sit_handoff=False, immediate_sit=False, sit_feedback=False, sit_feedback_v2=False):
    folder = 'sequence-sit-feedback-v2' if sit_feedback_v2 else 'sequence-sit-feedback' if sit_feedback else 'sequence-immediate-sit' if immediate_sit else 'sequence-sit-trial' if sit_handoff else 'sequence-menu-trial-v2' if menu_return_v2 else 'sequence-menu-trial' if menu_return else 'sequence-full-trial'
    loader.TRIAL = loader.ROOT / 'build' / folder
    loader.DLL = loader.TRIAL / 'SequenceFullTrial.dll'
    loader.FIXTURE = loader.TRIAL / 'native_dll_host.exe'


def self_test():
    path = loader.TRIAL / 'SequenceFullTrial.jsonl'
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
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument('--menu-return', action='store_true', help='Select the first menu-return-filter candidate build')
    variant.add_argument('--menu-return-v2', action='store_true', help='Select the corrected bounded-name candidate build')
    variant.add_argument('--sit-handoff', action='store_true', help='Select full dance with menu filter and one sit handoff')
    variant.add_argument('--immediate-sit', action='store_true', help='Prepare both channels before dance; directly submit sit after cleanup')
    variant.add_argument('--sit-feedback', action='store_true', help='Immediate sit plus bounded passive observation of its actual installed request IDs')
    variant.add_argument('--sit-feedback-v2', action='store_true', help='Background-capable sit feedback; foreground keys only; readiness before claim')
    args = parser.parse_args()
    configure(args.menu_return, args.menu_return_v2, args.sit_handoff, args.immediate_sit, args.sit_feedback, args.sit_feedback_v2)
    if args.self_test:
        if args.pid or args.load:
            parser.error('Do not combine self-test and game arguments')
        report = self_test()
    else:
        if not args.pid:
            parser.error('Explicit PID required')
        preflight = code_preflight(args.pid, args.menu_return or args.menu_return_v2 or args.sit_handoff or args.immediate_sit or args.sit_feedback or args.sit_feedback_v2, args.sit_handoff or args.immediate_sit or args.sit_feedback or args.sit_feedback_v2)
        report = loader.run(args.pid, args.load)
        report['code_preflight'] = preflight
    path = loader.TRIAL / ('loader-' + str(time.time_ns()) + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'report': str(path), **report}, indent=2))



