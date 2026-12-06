# HPC optimization: build once, query many times

**Part 1 submission.** This small Python project demonstrates loop-invariant code motion: moving repeated sorting and index construction outside a query loop. It is inspired by the libMesh example in [Azad et al. (2023)](https://foyzulhassan.github.io/files/MSR23_HPC.pdf).

## Start here

- [APA project report](submission/HPC_Optimization_Report.docx)
- [Source code and screenshots](submission/Implementation_and_Screenshots.docx)
- [Implementation](lookup.py): baseline and optimized versions together
- [Tests](test_lookup.py): correctness, boundaries, invalid inputs, and stress case
- [Benchmark](benchmark.py): reproduces the timing and memory comparison

## Run

Use Python 3.10 or newer; no third-party packages are needed. Measured with CPython 3.14.3 on Windows 11.

```sh
python lookup.py
python -m unittest -v
python benchmark.py
```

The full benchmark can take several minutes. It runs 27 cases (three input patterns, three record counts, three query counts), with five trials per version. A quick check is:

```sh
python benchmark.py --sizes 1000 --queries 1 10 --repeats 3 --output quick_results
```

## What changed?

Both versions use the same immutable record snapshot, sorting rule, and binary search. The baseline deliberately rebuilds the index for every query. The optimized version builds it once per batch. A query returns the smallest mass strictly above the threshold; the smallest particle ID breaks ties. Updating records requires rebuilding the index.

For 100,000 random records and 100 queries, the measured median batch time fell from 7,461.061 ms to 73.839 ms (101.05x). For one query, there was no consistent benefit. This is an educational comparison against redundant work, not a claim of beating an established HPC library or accelerating a whole simulation by 100x.

## Evidence

[results/summary.csv](results/summary.csv) contains medians, ranges, speedups, and peak traced Python allocations. [results/raw.csv](results/raw.csv) preserves all 270 timing samples. [results/environment.json](results/environment.json) records the environment, measurement scope, and source hashes. Input generation and correctness checks are untimed; index setup is timed in both versions. Memory is measured separately and excludes input records; it is not process RSS. Results are machine-dependent.

Comments describe program flow. Review them and explain the implementation in your own words before submission, especially where instructor policy requires personally written comments.
