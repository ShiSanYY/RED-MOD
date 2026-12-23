"""Observe one native body-submit call, or test deadline without a breakpoint.

Uses debugger hardware breakpoints; briefly pauses game execution. Never calls
the animation function, edits game resources, or operates saves.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import time
import ctypes as c
import struct
from probe_running_game import ROOT, Reader, inspect, find_game
from capture_revival_state import frame
from bounded_debugger import run_session, K


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--lifecycle', action='store_true', help='Correlate submit with the same event exit candidate')
    parser.add_argument('--camera-lifecycle', action='store_true', help='Observe one camera selector lifecycle; actor association is unverified')
    parser.add_argument('--check-only', action='store_true', help='Validate process and code without attaching a debugger')
    parser.add_argument('--resource-load',action='store_true',help='Observe animation resource request and its returned reference')
    parser.add_argument('--seconds', type=int, default=120)
    args = parser.parse_args()
    if not args.check_only:
        raise RuntimeError('Live tracing suspended after stutter and crash in resource_load_20260907T101831856028Z; investigate offline before re-enabling')
    if sum((args.preflight,args.lifecycle,args.camera_lifecycle,args.resource_load))>1: raise ValueError('Choose one mode')
    if not 1 <= args.seconds <= 120: raise ValueError('Duration must be 1..120')
    folder = ROOT/'research/debugger'
    signatures = json.loads((folder/'signatures.json').read_text(encoding='utf-8-sig'))
    for signature in signatures:
        path = folder/'portable/amd64'/signature['File']
        if signature['Status'] != 'Valid' or hashlib.sha256(path.read_bytes()).hexdigest().upper() != signature['SHA256']:
            raise ValueError('Debugger differs from verified Microsoft files')
    tests = json.loads((folder/'deadline_tests.json').read_text(encoding='utf-8'))
    if {r['mode'] for r in tests if r['passed']} != {'hit', 'deadline', 'cancel'}:
        raise ValueError('Fixture deadline tests have not passed')
    initial = inspect()
    game = find_game()
    if not game or game[0] != initial.get('pid') or initial.get('actor_survey', {}).get('identity') != 'Kliff' or not initial['actor_survey']['stable']:
        raise ValueError('Stable validated Kliff process required')
    scan = json.loads((ROOT/'research/runtime_candidate_scan.json').read_text(encoding='utf-8'))
    anchors = {int(p['hits'][0]['global_pointer_rva'],16) for p in scan['patterns'] if p['role']=='WorldSystem' and len(p['hits'])==1}
    if len(anchors) != 1: raise ValueError('Ambiguous anchor')
    reader = Reader(*game[:3])
    try:
        state = frame(reader, game[1], anchors.pop())
        actor, controller = int(state['actor'],16), int(state['controller'],16)
        receiver = reader.ptr(controller+0x110)
        if not state['stable'] or reader.ptr(receiver)!=controller or reader.ptr(receiver+8)!=actor:
            raise ValueError('Receiver ownership is not validated')
        target = game[1] + 0x9fdae0
        if reader.read(target, 8).hex() != '488bc44889581844':
            # Exact first bytes from the version-pinned local disassembly.
            raise ValueError('Body submit entry prefix differs')
        if args.lifecycle:
            if reader.read(game[1]+0xa634c0, 10).hex() != '48895c24184889742420':
                raise ValueError('Exit candidate prefix differs')
            if reader.ptr(game[1]+0x54ce1f8+0x328) != game[1]+0xa634c0:
                raise ValueError('Event exit vtable slot differs')
        if args.camera_lifecycle:
            for slot,entry,destination in ((0x318,0x33f0020,0x128f2240),(0x328,0x33f0380,0x128fc000)):
                if reader.ptr(game[1]+0x547a8a8+slot)!=game[1]+entry:
                    raise ValueError('Camera event vtable differs')
                expected=b'\xe9'+struct.pack('<i',destination-entry-5)
                if reader.read(game[1]+entry,5)!=expected:
                    raise ValueError('Camera lifecycle entry differs')
            for entry,prefix in ((0x128f2240,'48895c241048896c2418'),(0x128fc000,'48895c240848896c2410')):
                if reader.read(game[1]+entry,10).hex()!=prefix:
                    raise ValueError('Camera implementation prefix differs')
            if reader.read(game[1]+0x128fc0f5,5).hex()!='488b5c2430':
                raise ValueError('Camera cleanup epilogue differs')
        if args.resource_load:
            for entry,prefix in ((0x2dbd5e0,'48895c241848896c2420'),(0x2dbd755,'488bc7488b5c2470')):
                if reader.read(game[1]+entry,len(bytes.fromhex(prefix))).hex()!=prefix:
                    raise ValueError('Resource loader code differs')
    finally:
        reader.close()
    if args.check_only:
        print(json.dumps({'check_only':True,'pid':game[0],'actor':hex(actor),
                          'camera_lifecycle':args.camera_lifecycle,'code_checks_passed':True,
                          'resource_load':args.resource_load,
                          'debugger_started':False}))
        return
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    mode = 'deadline_preflight' if args.preflight else ('body_lifecycle' if args.lifecycle else 'body_submit')
    if args.camera_lifecycle: mode='camera_lifecycle'
    if args.resource_load: mode='resource_load'
    stem = mode+'_'+stamp
    if args.preflight:
        setup = '.echo DEADLINE_PREFLIGHT_NO_ANIMATION_BREAKPOINT'
    else:
        capture = ('.echo TRACE_HIT; ~.; r rcx,rdx,r8,r9,rsp,r15; dq @rsp Lc; '
                   '.echo SUBMIT_PACKET; db @rdx L98; '
                   '.if (poi(@rdx+18) != 0) { .echo RESOURCE_AT_BREAK; db poi(@rdx+18) L98; '
                   '.echo RESOURCE_NAME_CANDIDATE; da poi(poi(poi(@rdx+18)+18)) Lf0 }; '
                   f'.if (poi(@rsp) == {game[1]+0xa61987:#x}) {{ .echo CALLER_EVENT_CANDIDATE; db @r15 L188 }}; '
                   'k 8; bd *; .echo TRACE_CAPTURE_END; gc')
        setup = f'ba e 1 {target:#x} ".if (@rcx == {receiver:#x}) {{ {capture} }} .else {{ gc }}"'
        if args.lifecycle:
            # Only debugger pseudo-registers retain identity; never retain a
            # resource reference or mutate a game object. Exit may mean cancel.
            tests = json.loads((folder/'lifecycle_fixture.json').read_text(encoding='utf-8'))
            if not tests.get('passed'): raise ValueError('Paired breakpoint fixture has not passed')
            start = capture.replace('k 8; bd *; .echo TRACE_CAPTURE_END; gc',
                'k 8; .time; r @$t0=@r15; bd 0; .echo EVENT_SUBMIT_SEEN; gc')
            condition = f'(@rcx == {receiver:#x}) & (poi(@rsp) == {game[1]+0xa61987:#x})'
            end = ('.echo EVENT_EXIT_CANDIDATE; .time; r rcx,rdx,r8,r9; '
                   '.echo EXIT_CONTEXT; db @rdx L60; k 8; bd *; .echo TRACE_CAPTURE_END; gc')
            setup = (f'r @$t0=0; ba0 e 1 {target:#x} ".if ({condition}) {{ {start} }} .else {{ gc }}"; '
                     f'ba1 e 1 {game[1]+0xa634c0:#x} ".if ((@$t0 != 0) & (@rcx == @$t0)) {{ {end} }} .else {{ gc }}"')
        if args.camera_lifecycle:
            tests=json.loads((folder/'lifecycle_three_stage_fixture.json').read_text(encoding='utf-8'))
            if not tests.get('passed'): raise ValueError('Paired breakpoint fixture has not passed')
            # Bounded data reads at a known native method; actor association is
            # a candidate until captured context confirms it. No camera writes.
            snapshot=('.time; r rcx,rdx,r8,r9; .echo CAMERA_EVENT; db @rcx L48; '
                      '.echo CAMERA_CONTEXT; db @rdx L60; .echo CAMERA_TRACK; db @r8 Lb0; '
                      '.if (poi(@r8+68) != 0) { .if (poi(poi(@r8+68)+68) != 0) { '
                      '.echo CAMERA_MANAGER_LISTS; dq poi(poi(@r8+68)+68)+100 L6 } }; k 8; ')
            begin='.echo CAMERA_ENTER; '+snapshot+'r @$t0=@rcx; bd 0; gc'
            end=('.echo CAMERA_EXIT; '+snapshot+
                 'r @$t1=@rsp-28; r @$t2=0; '
                 '.if (poi(@r8+68) != 0) { r @$t2=poi(poi(@r8+68)+68) }; bd 1; be 2; gc')
            after=('.echo CAMERA_AFTER_CLEANUP; .time; r rsp; '
                   '.if (@$t2 != 0) { .echo CAMERA_MANAGER_AFTER; dq @$t2+100 L6 }; '
                   'bd *; .echo TRACE_CAPTURE_END; gc')
            # Observe implementation destinations, including direct callers that
            # bypass their jump stubs. Actor ownership is output, not assumed.
            guarded=(f'.if (poi(@rcx) == {game[1]+0x547a8a8:#x}) {{ {begin} }} '
                     '.else { .echo CAMERA_TYPE_MISMATCH; dq @rcx L1; bd *; .echo TRACE_CAPTURE_END; gc }')
            setup=(f'r @$t0=0; ba0 e 1 {game[1]+0x128f2240:#x} "{guarded}"; '
                   f'ba1 e 1 {game[1]+0x128fc000:#x} ".if ((@$t0 != 0) & (@rcx == @$t0)) {{ {end} }} .else {{ gc }}"; '
                   f'ba2 e 1 {game[1]+0x128fc0f5:#x} ".if (@rsp == @$t1) {{ {after} }} .else {{ gc }}"; bd 2')
    if args.resource_load:
        tests=json.loads((folder/'lifecycle_fixture.json').read_text(encoding='utf-8'))
        if not tests.get('passed'):raise ValueError('Lifecycle fixture required')
        begin=('.echo RESOURCE_LOAD_ENTER; .time; r rcx,rdx,r8,r9,rsp; dq @rsp L8; '
               '.echo REQUEST_NAME; da poi(poi(@r8)) Lf0; k 6; '
               'r @$t0=@rsp-58; r @$t1=@rdx; bd 0; be 1; gc')
        end=('.echo RESOURCE_LOAD_RETURN; .time; r rax,rdi,rsp; .echo OUTPUT_REFERENCE; dq @$t1 L1; '
             '.if (poi(@$t1) != 0) { .echo LOADED_OBJECT; db poi(@$t1) Ld0; '
             '.echo LOADED_NAME; da poi(poi(poi(@$t1)+18)) Lf0 }; '
             'bd *; .echo TRACE_CAPTURE_END; gc')
        # One request from the statically verified event-wrapper call site.
        # Name is evidence, not pre-labelled as meditation or player animation.
        setup=(f'r @$t0=0; r @$t1=0; ba0 e 1 {game[1]+0x2dbd5e0:#x} '
               f'".if (poi(@rsp) == {game[1]+0x2db93a4:#x}) {{ {begin} }} .else {{ gc }}"; '
               f'ba1 e 1 {game[1]+0x2dbd755:#x} ".if ((@$t1 != 0) & (@rsp == @$t0)) {{ {end} }} .else {{ gc }}"; bd 1')
    result = run_session(game[0], setup, folder, stem, 2 if args.preflight else args.seconds)
    result.update({'mode':mode,'actor':hex(actor),'receiver':hex(receiver),'function_rva':'0x9fdae0',
                   'limitation':'Observation of a native call only; no independent playback or completion guarantee'})
    if args.camera_lifecycle:
        result['function_rva']='0x128f2240'
        result['exit_function_rva']='0x128fc000'
        result['actor_filter_applied']=False
        result['limitation']='Camera selector lifecycle candidate; no proven pairing to sword dance or post-exit restoration'
    if args.resource_load:
        result['function_rva']='0x2dbd5e0'
        result['return_observation_rva']='0x2dbd755'
        result['limitation']='Native resource request observation only; readiness and independent playback not established'
    after = find_game()
    result['same_game_process'] = bool(after and after[:3]==game[:3])
    if result['same_game_process']:
        K.GetProcessTimes.argtypes = [c.c_void_p]+[c.POINTER(c.c_uint64)]*4
        K.GetProcessTimes.restype = c.c_int
        handle = K.OpenProcess(0x400, False, game[0])
        try:
            def ticks():
                values=[c.c_uint64() for _ in range(4)]
                if not K.GetProcessTimes(handle,*(c.byref(v) for v in values)): raise c.WinError(c.get_last_error())
                return values[2].value+values[3].value
            before=ticks();time.sleep(0.5)
            result['post_detach_cpu_ticks']=ticks()-before
        finally:
            K.CloseHandle(handle)
    (folder/(stem+'.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
