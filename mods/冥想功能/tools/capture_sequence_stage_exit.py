"""Capture a user-triggered original dance and its stage finalization.

Wait for READ_ONLY_CAPTURE_READY before triggering. Both project observation
settings cancel automatically. No playback calls, game file writes or unloads.
"""
import capture_sequence_lifecycle as capture

if __name__ == '__main__':
    capture.BUILD = capture.ROOT / 'build/sequence-stage-exit-observer'
    capture.CONFIG = capture.BUILD / 'SequenceStageExit.ini'
    capture.LOG = capture.BUILD / 'SequenceStageExit.jsonl'
    capture.DLL_NAME = 'SequenceStageExit.dll'
    capture.OBSERVED_EVENTS = ('stage_finalizer_observed',)
    capture.CAPACITY = 8
    capture.FORCE_DANCE = True
    capture.main()

