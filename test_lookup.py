"""Check outputs against a direct scan, including ties and snapshot behavior."""
import random
import unittest
from unittest.mock import patch
import lookup
from lookup import Particle, MassIndex, repeated_build, hoisted_build


class LookupTests(unittest.TestCase):
    def test_example_and_strict_boundary(self):
        records = [Particle(2, 20), Particle(0, 10), Particle(1, 20), Particle(3, 40)]
        expected = [records[1], records[2], records[3], None]
        for function in (repeated_build, hoisted_build):
            self.assertEqual(function(records, [0, 10, 20, 40]), expected)

    def test_empty_records(self):
        for function in (repeated_build, hoisted_build):
            self.assertEqual(function([], [-1, 0, 100]), [None, None, None])

    def test_empty_queries_skip_setup(self):
        with patch("lookup.MassIndex", side_effect=AssertionError("unused build")):
            self.assertEqual(repeated_build([], []), [])
            self.assertEqual(hoisted_build([], []), [])

    def test_single_record(self):
        record = Particle(0, 7)
        self.assertEqual(hoisted_build([record], [6, 7, 8]), [record, None, None])

    def test_invalid_record_values(self):
        for value in (-1, True, 1.5, "1", None):
            with self.assertRaises(ValueError):
                Particle(0, value)
            with self.assertRaises(ValueError):
                Particle(value, 1)

    def test_invalid_queries_and_record_types(self):
        with self.assertRaises(TypeError):
            MassIndex([object()])
        for function in (repeated_build, hoisted_build):
            for value in (True, 1.5, "1", None):
                with self.assertRaises(ValueError):
                    function([Particle(0, 1)], [value])

    def test_snapshot_requires_explicit_rebuild(self):
        records = [Particle(0, 30)]
        index = MassIndex(records)
        records.append(Particle(1, 20))
        self.assertEqual(index.first_heavier(10).mass_units, 30)
        self.assertEqual(MassIndex(records).first_heavier(10).mass_units, 20)

    def test_input_iterators_and_no_mutation(self):
        records = [Particle(1, 8), Particle(0, 2)]
        before = records.copy()
        for function in (repeated_build, hoisted_build):
            self.assertEqual(function(iter(records), iter([1, 5])), [records[1], records[0]])
            self.assertEqual(records, before)

    def test_build_counts(self):
        for function, expected in ((repeated_build, 4), (hoisted_build, 1)):
            with patch("lookup.MassIndex", wraps=MassIndex) as constructor:
                function([Particle(0, 1)], [0, 1, 2, 3])
                self.assertEqual(constructor.call_count, expected)

    def test_random_queries_against_scan(self):
        rng = random.Random(532)
        for size in (0, 1, 10, 100, 1000):
            records = [Particle(i, rng.randrange(100)) for i in range(size)]
            thresholds = [rng.randrange(-1, 102) for _ in range(50)]
            # This oracle scans and selects directly; it does not use bisect.
            expected = [min((r for r in records if r.mass_units > t),
                            key=lambda r: (r.mass_units, r.particle_id), default=None)
                        for t in thresholds]
            self.assertEqual(repeated_build(records, thresholds), expected)
            self.assertEqual(hoisted_build(records, thresholds), expected)

    def test_large_equal_mass_stress(self):
        records = [Particle(i, 5) for i in reversed(range(100000))]
        self.assertEqual(hoisted_build(records, [4, 5]), [Particle(0, 5), None])


if __name__ == "__main__":
    unittest.main(verbosity=2)
