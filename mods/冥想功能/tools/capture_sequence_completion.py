"""Capture a user-triggered original dance and its root terminal notification.

Wait for READ_ONLY_CAPTURE_READY before triggering. Both project observation
settings cancel automatically. No playback calls, game file writes or unloads.
"""
import capture_sequence_lifecycle as capture

if __name__ == '__main__':
    capture.BUILD = capture.ROOT / 'build/sequence-completion-observer'
    capture.CONFIG = capture.BUILD / 'SequenceCompletion.ini'
    capture.LOG = capture.BUILD / 'SequenceCompletion.jsonl'
    capture.DLL_NAME = 'SequenceCompletion.dll'
    capture.OBSERVED_EVENTS = ('sequence_terminal_dispatch',)
    capture.CAPACITY = 8
    capture.FORCE_DANCE = True
    capture.main()
