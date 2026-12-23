"""Output flood must preserve cleanup markers without unbounded memory."""
import queue
import unittest
from trace_output_buffer import TraceOutputBuffer

class BufferTests(unittest.TestCase):
    def test_flood_keeps_unique_control_and_latest_data(self):
        output = TraceOutputBuffer(capacity=4)
        output.put('TRACE_ARMED\n')
        for i in range(10000):
            output.put(str(i) + '\n')
            output.put('TRACE_ARMED\n')
        output.put('TRACE_STOP_READY\n')
        self.assertEqual(len(output.data), 4)
        self.assertEqual(len(output.control), 2)
        self.assertEqual(output.dropped_count(), 9996)
        actual = []
        while not output.empty():
            actual.append(output.get(0))
        self.assertEqual(actual, ['TRACE_ARMED\n', '9996\n', '9997\n', '9998\n', '9999\n', 'TRACE_STOP_READY\n'])

    def test_long_output_and_timeout(self):
        output = TraceOutputBuffer(capacity=1, line_limit=32)
        output.put('x' * 100000)
        self.assertEqual(output.get(0), 'x' * 32)
        self.assertEqual(output.dropped_count(), 1)
        with self.assertRaises(queue.Empty):
            output.get(0.001)

if __name__ == '__main__':
    unittest.main()
