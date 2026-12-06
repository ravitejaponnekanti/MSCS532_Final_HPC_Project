"""Measure complete batches, including index construction, with standard Python.

Run: python benchmark.py
Data generation, correctness checks, and output writing are outside timing.
"""
import argparse
import csv
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import statistics
import sys
from time import perf_counter_ns
import tracemalloc
from lookup import Particle, repeated_build, hoisted_build


def dataset(size, pattern):
    rng = random.Random(532 + size)
    masses = [rng.randrange(size * 2) for _ in range(size)]
    if pattern == "sorted":
        masses.sort()
    elif pattern == "equal":
        masses = [size] * size
    return tuple(Particle(i, mass) for i, mass in enumerate(masses))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[1000, 10000, 100000])
    parser.add_argument("--queries", type=int, nargs="+", default=[1, 10, 100])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    if min(args.sizes + args.queries + [args.repeats]) < 1:
        parser.error("sizes, queries, and repeats must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    raw, summary = [], []
    functions = {"baseline": repeated_build, "optimized": hoisted_build}
    for pattern in ("random", "sorted", "equal"):
        for size in args.sizes:
            records = dataset(size, pattern)
            for count in args.queries:
                rng = random.Random(532 + count)
                thresholds = tuple(rng.randrange(-1, size * 2 + 1) for _ in range(count))
                # A direct scan provides an independent answer for every query.
                expected = [min((r for r in records if r.mass_units > t),
                                key=lambda r: (r.mass_units, r.particle_id), default=None)
                            for t in thresholds]
                for function in functions.values():
                    assert function(records, thresholds) == expected  # untimed warm-up
                samples = {name: [] for name in functions}
                for repeat in range(args.repeats):
                    # Alternation reduces systematic first-run/order advantage.
                    order = list(functions) if repeat % 2 == 0 else list(reversed(functions))
                    for name in order:
                        gc.collect()
                        start = perf_counter_ns()
                        answer = functions[name](records, thresholds)
                        elapsed = perf_counter_ns() - start
                        assert answer == expected
                        samples[name].append(elapsed)
                        raw.append(dict(pattern=pattern,records=size,queries=count,
                                        trial=repeat+1,implementation=name,batch_ns=elapsed))
                medians = {name: statistics.median(values) for name, values in samples.items()}
                for name, values in samples.items():
                    # Trace separately; timings above do not include tracing overhead.
                    gc.collect()
                    tracemalloc.start()
                    answer = functions[name](records, thresholds)
                    retained, peak = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    assert answer == expected
                    summary.append(dict(pattern=pattern,records=size,queries=count,
                        implementation=name,median_ns=medians[name],min_ns=min(values),
                        max_ns=max(values),trials=len(values),peak_bytes=peak,
                        retained_answer_bytes=retained,
                        speedup=medians["baseline"]/medians["optimized"]))
                print(f"{pattern:6} n={size:6} q={count:3} "
                      f"baseline={medians['baseline']/1e6:9.3f} ms "
                      f"optimized={medians['optimized']/1e6:9.3f} ms "
                      f"speedup={medians['baseline']/medians['optimized']:.2f}x", flush=True)
    write_csv(args.output/"raw.csv", raw)
    write_csv(args.output/"summary.csv", summary)
    environment = dict(python=sys.version,platform=platform.platform(),processor=platform.processor(),
        logical_cpus=os.cpu_count(),sizes=args.sizes,queries=args.queries,repeats=args.repeats,
        seed=532,gc_enabled=gc.isenabled(),memory_passes=1,
        timing_scope="full batch including setup; excludes dataset generation and correctness checks",
        memory_scope="incremental traced Python allocations; excludes input records; not RSS",
        source_sha256={name:hashlib.sha256(Path(name).read_bytes()).hexdigest()
                       for name in ("lookup.py","test_lookup.py","benchmark.py")})
    (args.output/"environment.json").write_text(json.dumps(environment,indent=2),encoding="utf-8")


if __name__ == "__main__":
    main()
