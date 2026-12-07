import unittest

import fast_path_planned_bench_v8 as bench


class BenchV8Tests(unittest.TestCase):
    def test_self_verify_with_placeholder_prose(self):
        bench.self_verify(bench.placeholder_prose())

    def test_stream_is_fifty_jobs_per_shape(self):
        prose = bench.placeholder_prose()
        for shape in bench.SHAPES:
            self.assertEqual(len(bench.stream(shape, prose=prose)), 50)


if __name__ == "__main__":
    unittest.main()
