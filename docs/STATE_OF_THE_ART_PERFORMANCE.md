# Perl Performance Measurement State of the Art (2026)

## Executive Summary

Measuring Perl code accurately requires more than wall-clock timing. Modern Perl interpreters introduce hash-order randomization, lazy compilation, copy-on-write strings, and operating-system scheduling noise. On shared CI runners, raw elapsed time fluctuates enough to hide real regressions or trigger false alarms.

`template-perl` pairs **deterministic instrumentation** (Valgrind Cachegrind estimated cycles with `--cache-sim=yes`) with **non-parametric wall-clock statistics** (Mann-Whitney U test and Cliff's delta) inside a same-job A/B comparison. Structural invariants (regex bytecode, memory leaks, startup `%INC` count, and `Devel::Size` payload footprint) run as repeatable tests in `xt/perf/`.

## Table of Contents

1. [Benchmarking Tools and Limitations](#1-benchmarking-tools-and-limitations)
2. [Why Instruction Count Alone Is Not Enough](#2-why-instruction-count-alone-is-not-enough)
3. [Controlling Noise and Experimental Bias](#3-controlling-noise-and-experimental-bias)
4. [Statistical Analysis and Regression Gating](#4-statistical-analysis-and-regression-gating)
5. [Profiling with Devel::NYTProf](#5-profiling-with-develnytprof)
6. [Startup Time, Module Footprint, and Memory Safety](#6-startup-time-module-footprint-and-memory-safety)
7. [Structural Invariants and Anti-Backtracking Checks](#7-structural-invariants-and-anti-backtracking-checks)
8. [Latency Measurement and Coordinated Omission](#8-latency-measurement-and-coordinated-omission)

---

## 1. Benchmarking Tools and Limitations

| Tool | Role | Strengths | Limitations |
| :--- | :--- | :--- | :--- |
| `Benchmark.pm` / `cmpthese` | Core timing | Zero dependencies, quick ad-hoc checks | Reports arithmetic means and rates only; no sample storage, no outlier handling, no non-parametric tests, no JSON output. |
| `Dumbbench` | Statistical timing | Outlier filtering, confidence intervals, adaptive sampling | External CPAN dependency; slower startup; no built-in cachegrind integration or equivalence checksums. |
| `Local::Bench` (this template) | Core-only harness | Zero CPAN dependencies; `CLOCK_MONOTONIC`; auto-calibration; variant equivalence checksums; JSON samples; `--fixed` mode for Cachegrind | Simple batch loop; does not model open-loop request arrivals. |
| `hyperfine` | End-to-end CLI / startup timing | Warmup, statistical summary, JSON export | Process-level only; too coarse for sub-microsecond Perl functions. |
| Valgrind Cachegrind | Deterministic CPU and cache counters | Immune to runner CPU contention; tracks `Ir`, `Dr`, `Dw`, L1/LL misses | 20–50× runtime slowdown; Linux only; models a synthetic cache hierarchy, not branch misprediction or IPC. |

## 2. Why Instruction Count Alone Is Not Enough

Counting only executed instructions (`Ir`) catches algorithmic blowups and extra opcode dispatch, but two instructions do not cost the same time:

- A cached L1 hit finishes in a few cycles.
- A last-level (LL) cache miss stalls longer.
- A main-memory (RAM) miss stalls an order of magnitude longer.

`template-perl` computes the `iai-callgrind` estimated-cycles model from Cachegrind `--cache-sim=yes` counters:

```text
L1_hits    = (Ir + Dr + Dw) - (I1mr + D1mr + D1mw)
LL_hits    = (I1mr + D1mr + D1mw) - (ILmr + DLmr + DLmw)
RAM_hits   = ILmr + DLmr + DLmw
est_cycles = L1_hits + 5 * LL_hits + 35 * RAM_hits
```

The report prints raw `Ir` alongside `est_cycles`. Cachegrind still does not capture SIMD port pressure, branch misprediction penalties, or kernel syscall latency, so `template-perl` keeps wall-clock comparison active by default (`perf_gate = "both"`).

### Nix `perl.withPackages` Note

Nix wraps `perl.withPackages` inside a small binary that sets `PERL5LIB` and calls `execve` on the underlying Perl binary. Cachegrind must run with `--trace-children=yes --cachegrind-out-file=.../cg.%p.out` so Valgrind traces into the real Perl interpreter. Subtracting a `--fixed 0` baseline run removes interpreter and module-load overhead from the reported counts.

## 3. Controlling Noise and Experimental Bias

1. **Disable hash randomization during benchmarks:** Perl randomizes hash seed and traversal order on every run. Set `PERL_HASH_SEED=0`, `PERL_PERTURB_KEYS=0`, and `LC_ALL=C` in every benchmark and Cachegrind invocation.
2. **Pin to one CPU core:** Use `taskset -c 0` when available so OS migration does not invalidate L1/L2 caches mid-trial.
3. **Warm up and calibrate:** Run one warmup call to trigger lazy compilation (for example, `Type::Params` code generation) and double batch iterations until each trial lasts at least `--min-time` seconds (default `0.05` s).
4. **Prevent dead-code elimination and silent bugs:** Have every variant return a result, store it in a package scalar sink, and compare canonical `JSON::PP` digests across variants of each case.
5. **Measure base and head in the same job:** Same-job A/B comparison using a detached `git worktree` removes cross-runner hardware drift and avoids committing stale baselines. Alternating base and head execution per benchmark file reduces thermal and background-load drift.
6. **Follow Kalibera and Jones (2013):** Treat benchmark runs as hierarchical samples (trials within a process invocation, across interleaved base/head runs) rather than trusting a single mean.

## 4. Statistical Analysis and Regression Gating

Wall-clock timing distributions are right-skewed because of preemption and CPU frequency scaling. Arithmetic means amplify outliers. `scripts/perf/compare-bench.pl` uses:

- **Median** as the central tendency estimator and **MAD** (median absolute deviation) for spread.
- **Mann-Whitney U test** (tie-corrected normal approximation using `POSIX::erfc`) for the two-sided p-value.
- **Cliff's delta** (`[-1, +1]`, positive means head is slower) for non-parametric effect size.

Default `perf_gate = "both"` fails when **either** condition holds:

1. Estimated cycles rise by more than `perf_max_regression_pct` (default `3%`).
2. Wall time shows **all three**: `p < 0.01`, `|Cliff's delta| >= 0.33` (medium effect, `delta > 0`), and head median is more than `perf_max_walltime_regression_pct` (default `10%`) slower.

Cases that exist only on `HEAD` are labeled `new` and do not fail the gate.

## 5. Profiling with `Devel::NYTProf`

`Devel::NYTProf` provides line-level, block-level, and subroutine-level exclusive/inclusive timings plus interactive HTML flame graphs. Because it adds runtime instrumentation overhead and outputs human-oriented reports, keep it out of blocking CI gates. Run it locally via `./scripts/perf/profile.sh`.

## 6. Startup Time, Module Footprint, and Memory Safety

Perl CLI tools and preforked workers pay module load costs once per process:

- **`%INC` count (`xt/perf/03-footprint.t`):** Counts loaded modules after `use <Module>`. For example, a strict `Type::Params` + `Types::Standard` + `autodie` starter module loads 41–42 modules. Track this budget explicitly so accidental heavy imports are caught immediately.
- **`Devel::Size::total_size`:** Measures memory footprint of representative data structures.
- **`Test::LeakTrace::no_leaks_ok` (`xt/perf/01-leaks.t`):** Detects reference cycles and leaked SVs after warmup.
- **`hyperfine` (`scripts/perf/startup.sh`):** Tracks process startup time in report-only mode.

## 7. Structural Invariants and Anti-Backtracking Checks

Many Perl performance optimizations depend on compiler or regex-engine invariants that can break silently during refactoring. Test them deterministically in `xt/perf/` without timing noise:

- Run `perl -Mre=debug` via `IPC::Open3` (note: `re=debug` prints to `STDERR`) to confirm `SUSPEND` frames exist and unexpected `WHILEM` frames do not.
- Add a tight runtime check on adversarial non-matching input (for example `'a' x 64 . '!'`) to catch ReDoS regressions.
- Note that nested bounded possessive quantifiers such as `(?:[-_][a-z0-9]++){0,7}+` emit `WHILEM` inside a `SUSPEND` frame, while flat possessive quantifiers such as `a++` emit `SUSPEND` with no `WHILEM`.

## 8. Latency Measurement and Coordinated Omission

Batch microbenchmarks measure service throughput, not tail latency under arrival bursts. When benchmarking Perl network services (for example Mojolicious, `EV`, or `IO::Async`), record request latency against scheduled send times rather than actual send times so pauses do not mask queued waits (Coordinated Omission). Report `p50`, `p95`, `p99`, and `p99.9` percentiles instead of averages.

## 9. Waivers, Differential Fuzzing, and Trend Records

- **Measured lint waivers:** Non-safety style rules can hurt hot-loop throughput or memory layout. Requiring deterministic Cachegrind cycle ratios, statistically significant wall-time gains, or `Devel::Size` ratios on every CI run prevents permanent unverified exceptions. Safety, security, CERT, and bug-theme policies remain non-waivable, and `--security` always runs `perlcritic --force`.
- **Differential property fuzzing:** Pure Perl has no standard coverage-guided fuzzer like libFuzzer or AFL++. Seeded differential testing (`Local::Fuzz`) compares every waived function (and parsers on untrusted input) against a lint-clean reference across a fixed edge corpus and thousands of randomized inputs (`10,000` per PR, `100,000` on scheduled CI).
- **Default-branch trend history:** Same-job A/B checks catch single-PR spikes but miss slow multi-PR drift. Appending `flake.lock`-keyed records to a cached `perf/history.jsonl` surfaces drift over the last 20 default-branch runs without committing generated artifacts.
