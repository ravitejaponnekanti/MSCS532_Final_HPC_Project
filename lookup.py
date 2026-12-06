"""Demonstrate loop-invariant index construction on synthetic particle records.

This is a single-process teaching example, not a molecular simulation.
Comments explain program flow; review and personalize them before submission.
"""
from bisect import bisect_right
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Particle:
    """An immutable record; mass_units is a synthetic integer, not a real mass."""
    particle_id: int
    mass_units: int

    def __post_init__(self):
        # Reject bool as well as negative or non-integer identifiers and masses.
        for value in (self.particle_id, self.mass_units):
            if type(value) is not int or value < 0:
                raise ValueError("ID and mass must be nonnegative integers")


class MassIndex:
    """Hold a sorted snapshot and its search keys for repeated threshold queries."""
    def __init__(self, records):
        # Make our own immutable view so later edits to the input list do not
        # silently change the index. Updating data requires a new MassIndex.
        records = tuple(records)
        if any(not isinstance(record, Particle) for record in records):
            raise TypeError("records must contain Particle objects")
        self._ordered = tuple(sorted(
            records, key=lambda record: (record.mass_units, record.particle_id)))
        # Precompute keys once rather than extracting masses at each comparison.
        self._masses = tuple(record.mass_units for record in self._ordered)

    def first_heavier(self, threshold):
        """Return the first record strictly heavier than threshold, or None."""
        if type(threshold) is not int:
            raise ValueError("threshold must be an integer")
        # bisect_right skips every equal mass; the following record is the
        # smallest qualifying mass, with the smallest ID breaking mass ties.
        position = bisect_right(self._masses, threshold)
        if position == len(self._ordered):
            return None
        return self._ordered[position]


def repeated_build(records, thresholds):
    """Baseline: rebuild the same sorted snapshot inside the query loop."""
    # Snapshot the input once so both versions accept a one-use input iterator.
    records = tuple(records)
    answers = []
    for threshold in thresholds:
        index = MassIndex(records)
        answers.append(index.first_heavier(threshold))
    return answers


def hoisted_build(records, thresholds):
    """Optimization: move invariant setup outside the query loop."""
    records = tuple(records)
    thresholds = tuple(thresholds)
    if not thresholds:
        return []  # An empty request should not pay for an unused index.
    index = MassIndex(records)
    return [index.first_heavier(threshold) for threshold in thresholds]


if __name__ == "__main__":
    records = [Particle(2, 20), Particle(0, 10), Particle(1, 20), Particle(3, 40)]
    thresholds = [0, 10, 20, 40]
    baseline = repeated_build(records, thresholds)
    optimized = hoisted_build(records, thresholds)
    assert baseline == optimized
    for threshold, answer in zip(thresholds, optimized):
        print(f"threshold={threshold:2} -> {answer}")
    print("Same answers; baseline builds 4 indexes, optimized builds 1.")
