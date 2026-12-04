import unittest

from smartdish_qw_to_return_p2_schedstat import delta, parse_schedstat


def row(start, runtime, wait, slices):
    return {"pid": 8, "pid_start_ticks": 16, "tid": 9, "tid_start_ticks": start,
            "cpu_ticks": 0, "comm": "gz-worker",
            "schedstat": dict(runtime_ns=runtime, runqueue_wait_ns=wait, timeslices=slices)}

class Schedstat(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_schedstat("7 3 2\n"),
                         dict(runtime_ns=7, runqueue_wait_ns=3, timeslices=2))
        for bad in ("7 3", "-1 0 0", "?", "0 0 0 1"):
            with self.assertRaisesRegex(ValueError, "SCHEDSTAT_FORMAT"):
                parse_schedstat(bad)

    def test_deltas_are_cumulative_and_do_not_attribute_reused_tid(self):
        old, new = row(21,100,50,5),row(21,200,90,8)
        x=delta(old,new)
        self.assertEqual(x,dict(runtime_ns=100,runqueue_wait_ns=40,timeslices=3))
        self.assertIsNone(delta(old,row(22,300,100,10)))
        self.assertIsNone(delta(old,row(21,200,40,8)))
        self.assertIsNone(delta(old,dict(new,schedstat=None)))

    def test_disabled_or_unpopulated_wait_is_not_zero_proof(self):
        first, last = row(21,100,0,0),row(21,200,0,0)
        self.assertIsNone(delta(first,last)["runqueue_wait_ns"])
