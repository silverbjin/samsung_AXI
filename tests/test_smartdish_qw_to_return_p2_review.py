import unittest
from smartdish_qw_to_return_p2_review import sched_series

def row(at, runtime, waits):
    return dict(start_steady_ns=at,end_steady_ns=at+3,
                rows=[dict(pid=8,tid=9,pid_start_ticks=1,tid_start_ticks=2,
                 schedstat=dict(runtime_ns=runtime,runqueue_wait_ns=waits,timeslices=runtime))],
                truncated=False,unavailable=0)

class Review(unittest.TestCase):
    def test_join_coarse_window_without_fabricating_zero_coverage(self):
        r=sched_series([row(10,3,4),row(20,8,8),row(30,13,12),
                        row(40,18,16),row(50,23,20)],1,60)
        self.assertEqual(r["runtime_ns_same_identity_lower_bound"],20)
        self.assertEqual(r["runqueue_wait_ns_same_identity_lower_bound"],16)
        self.assertEqual(r["available_deltas"],4)
        self.assertEqual(r["status"],"SAMPLED")

    def test_false_or_absent_scope_holds(self):
        with self.assertRaisesRegex(ValueError,"P2_SERIES_COVERAGE"):
            sched_series([row(10,3,4)],1,60)
