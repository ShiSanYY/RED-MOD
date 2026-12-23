"""Bounded debugger output; unique control markers survive output floods."""
from collections import deque
import queue
import threading
import time

MARKERS = frozenset({'TRACE_ARMED', 'TRACE_HIT', 'TRACE_STOP_READY',
                     'TRACE_CAPTURE_END', 'TRACE_BUDGET_END'})

class TraceOutputBuffer:
    def __init__(self, capacity=2048, line_limit=8192):
        if capacity < 1 or line_limit < 1:
            raise ValueError('Positive bounds required')
        self.capacity, self.line_limit = capacity, line_limit
        self.data, self.control = deque(), deque()
        self.seen = set()
        self.sequence = 0
        self.dropped = 0
        self.condition = threading.Condition()

    def put(self, line):
        with self.condition:
            self.sequence += 1
            marker = line.strip()
            item = (self.sequence, line[:self.line_limit])
            if marker in MARKERS:
                if marker not in self.seen:
                    self.seen.add(marker)
                    self.control.append(item)
            else:
                if len(self.data) == self.capacity:
                    self.data.popleft()
                    self.dropped += 1
                if len(line) > self.line_limit:
                    self.dropped += 1
                self.data.append(item)
            self.condition.notify()

    def get(self, timeout):
        deadline = time.monotonic() + timeout
        with self.condition:
            while not self.data and not self.control:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise queue.Empty
                self.condition.wait(remaining)
            source = self.data
            if self.control and (not self.data or self.control[0][0] < self.data[0][0]):
                source = self.control
            return source.popleft()[1]

    def empty(self):
        with self.condition:
            return not self.data and not self.control

    def dropped_count(self):
        with self.condition:
            return self.dropped

    def marker_seen(self, marker):
        with self.condition:
            return marker in self.seen
