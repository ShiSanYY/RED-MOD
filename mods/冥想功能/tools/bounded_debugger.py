"""CDB session with a deadline and cooperative detach; never kills a target."""
import ctypes as c
from contextlib import nullcontext
from ctypes import wintypes as w
import os
from pathlib import Path
import queue
import signal
import subprocess
import threading
import time
from trace_output_buffer import TraceOutputBuffer, MARKERS
from debug_target_policy import assert_debug_target_allowed

K = c.WinDLL('kernel32', use_last_error=True)
K.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]; K.OpenProcess.restype = w.HANDLE
K.CloseHandle.argtypes = [w.HANDLE]; K.CloseHandle.restype = w.BOOL
K.DebugBreakProcess.argtypes = [w.HANDLE]; K.DebugBreakProcess.restype = w.BOOL
K.CheckRemoteDebuggerPresent.argtypes = [w.HANDLE, c.POINTER(w.BOOL)]
K.CheckRemoteDebuggerPresent.restype = w.BOOL


def attached(handle):
    state = w.BOOL()
    if not K.CheckRemoteDebuggerPresent(handle, c.byref(state)):
        raise c.WinError(c.get_last_error())
    return bool(state.value)


def run_session(pid, setup, folder, stem, seconds, cancel_after=None, *, autonomous_cleanup=False):
    assert_debug_target_allowed(pid)
    # Defer Ctrl+C into the existing cooperative stop protocol. A second
    # Ctrl+C must not bypass cleanup. This does not cover forced termination.
    if threading.current_thread() is not threading.main_thread():
        raise RuntimeError('Debugger sessions require the main thread for SIGINT handling')
    interrupted = threading.Event()
    previous = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, lambda signum, frame: interrupted.set())
    try:
        return _run_session(pid, setup, folder, stem, seconds, cancel_after, interrupted, autonomous_cleanup)
    finally:
        signal.signal(signal.SIGINT, previous)


def _run_session(pid, setup, folder, stem, seconds, cancel_after, interrupted, autonomous_cleanup):
    assert_debug_target_allowed(pid)
    if not 1 <= seconds <= 120 or not stem.replace('_', '').isalnum():
        raise ValueError('Invalid duration or output stem')
    folder = Path(folder).resolve()
    # Full-access handle is restricted here to the debugger interrupt and queries.
    handle = K.OpenProcess(0x1fffff, False, pid)
    if not handle:
        raise c.WinError(c.get_last_error())
    proc = None
    log = None
    log_path = folder / (stem + '.log')
    cancel_path = folder / (stem + '.cancel')
    result = {'target_pid': pid, 'log': str(log_path), 'cancel_path': str(cancel_path)}
    try:
        if attached(handle):
            raise ValueError('Existing debugger present')
        env = os.environ.copy()
        env['_NT_SYMBOL_PATH'] = str(folder/'symbols')
        env['_NT_ALT_SYMBOL_PATH'] = ''
        # A timeout interrupt is EXCEPTION_BREAKPOINT, distinct from the
        # hardware execution breakpoint (EXCEPTION_SINGLE_STEP).
        if '.detach' in setup or '.kill' in setup:
            raise ValueError('Only the session controller may detach')
        cleanup_body = 'bc *; .echo TRACE_STOP_READY'
        if autonomous_cleanup:
            cleanup_body += '; .detach /h; q'
        cleanup = 'sxe -c "' + cleanup_body + '" bpe; '
        commands = cleanup + setup + '; .echo TRACE_ARMED; g'
        # Fail before attaching if the output exists or cannot be created.
        # Opening it after Popen could strand an attached debugger on failure.
        log = log_path.open('x', encoding='utf-8')
        if interrupted.is_set():
            raise InterruptedError('Stopped before debugger launch')
        proc = subprocess.Popen([str(folder/'portable/amd64/cdb.exe'), '-pd', '-p', str(pid), '-c', commands],
                                cwd=folder, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors='replace',
                                creationflags=subprocess.CREATE_NO_WINDOW)
        result['debugger_pid'] = proc.pid
        lines = TraceOutputBuffer()
        reader_errors = []
        def pump():
            try:
                while True:
                    line = proc.stdout.readline(8193)
                    if not line:
                        break
                    lines.put(line)
            except (OSError, ValueError) as error:
                reader_errors.append(type(error).__name__ + ': ' + str(error))
        thread = threading.Thread(target=pump, daemon=True)
        thread.start()
        start = time.monotonic()
        armed_at = None
        stop_at = None
        stop_reason = None
        markers = set()
        log_failed = False
        def report_progress(message):
            # A closed caller stdout must not abort debugger cleanup.
            try:
                print(message, flush=True)
            except OSError as error:
                result['progress_output_error'] = str(error)
        # Close in finally: a disk-full flush/close error must not replace the
        # detach result after the control handshake has completed.
        with nullcontext(log):
            while True:
                try:
                    line = lines.get(timeout=0.1)
                    if not log_failed:
                        try:
                            log.write(line); log.flush()
                        except OSError as error:
                            # Keep consuming control markers even if evidence
                            # storage fails. Request the normal stop handshake.
                            log_failed = True
                            result['log_error'] = type(error).__name__ + ': ' + str(error)
                    marker = line.strip()
                    if marker in MARKERS:
                        markers.add(marker)
                    if marker == 'TRACE_STOP_READY' and not autonomous_cleanup:
                        # Acknowledge the actual interrupt event before detaching.
                        # Never detach while a requested break is still in flight.
                        proc.stdin.write('.detach /h; q\n'); proc.stdin.flush()
                    if marker == 'TRACE_ARMED' and armed_at is None:
                        armed_at = time.monotonic()
                        report_progress('TRACE_ARMED ' + str(log_path))
                except queue.Empty:
                    pass
                if proc.poll() is not None and not thread.is_alive() and lines.empty():
                    break
                now = time.monotonic()
                # The reader may already have observed ARMED while the main
                # loop still drains older output. Treat that as running before
                # deciding how to stop; queued stdin alone cannot stop it.
                if armed_at is None and lines.marker_seen('TRACE_ARMED'):
                    armed_at = now
                    report_progress('TRACE_ARMED ' + str(log_path))
                reason = None
                if reader_errors:
                    result['reader_error'] = reader_errors[0]
                    reason = 'reader_failure'
                elif lines.dropped_count():
                    reason = 'output_overflow'
                elif log_failed:
                    reason = 'log_failure'
                elif armed_at is None and now-start > 15:
                    reason = 'setup_timeout'
                elif armed_at is not None:
                    if interrupted.is_set():
                        reason = 'sigint'
                    elif 'TRACE_BUDGET_END' in markers:
                        reason = 'hit_budget'
                    elif 'TRACE_CAPTURE_END' in markers:
                        reason = 'capture'
                    elif now-armed_at >= seconds:
                        reason = 'deadline'
                    elif cancel_path.exists() or (cancel_after is not None and now-armed_at >= cancel_after):
                        reason = 'cancel'
                if reason and stop_at is None and proc.poll() is None:
                    stop_at, stop_reason = now, reason
                    # Target hit commands resume with gc; they never detach.
                    # This avoids racing an interrupt against an automatic detach.
                    if armed_at is not None and attached(handle):
                        if not K.DebugBreakProcess(handle):
                            result['interrupt_error'] = c.get_last_error()
                    elif armed_at is None:
                        proc.stdin.write('bc *; .detach /h; q\n'); proc.stdin.flush()
                    report_progress('TRACE_STOP_REQUESTED ' + reason)
                if stop_at is not None and now-stop_at > 10 and proc.poll() is None:
                    result['status'] = 'cleanup_pending_do_not_kill'
                    break
        result.update({'exit_code': proc.poll(), 'markers': sorted(markers), 'stop_reason': stop_reason,
                       'debugger_attached_after': attached(handle), 'elapsed': time.monotonic()-start})
        result['dropped_output_chunks'] = lines.dropped_count()
        result['clean_detach'] = result['exit_code'] == 0 and not result['debugger_attached_after']
        result['target_health_assessed'] = False
        result['sigint_received'] = interrupted.is_set()
        result['autonomous_cleanup'] = autonomous_cleanup
        return result
    finally:
        if log is not None:
            try:
                log.close()
            except OSError as error:
                result['log_close_error'] = str(error)
        K.CloseHandle(handle)
