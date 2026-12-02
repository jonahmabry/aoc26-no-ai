"""Empirical runtime / memory profiler with Big-O estimation.

Big-O can't be proven by running code, but it can be *estimated*: run the
function on inputs of growing size n, measure time and peak memory at each
size, then see which growth curve (1, log n, n, n log n, n^2, n^3) fits best.

Usage from the command line:

    uv run profile 3            # day 3, both parts, real puzzle input
    uv run profile 3 2          # day 3, part 2 only
    uv run profile 3 --example  # use the puzzle's example input instead
    uv run profile path/to/file.py:my_func --input data.txt

Usage from Python, for any function and any kind of input:

    from aoc26.profiler import analyze
    analyze(sorted, lambda n: list(range(n, 0, -1)), sizes=[1_000, 10_000, 100_000])
"""

import argparse
import contextlib
import gc
import importlib
import importlib.util
import math
import sys
import time
import tracemalloc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

PACKAGE = __name__.split(".")[0]
YEAR = 2000 + int(PACKAGE[3:])

# Candidate growth curves, simplest first (ties go to the simpler one).
COMPLEXITIES: dict[str, Callable[[int], float]] = {
    "O(1)": lambda n: 1.0,
    "O(log n)": lambda n: math.log2(n) if n > 1 else 0.0,
    "O(n)": lambda n: float(n),
    "O(n log n)": lambda n: n * math.log2(n) if n > 1 else 0.0,
    "O(n^2)": lambda n: float(n) ** 2,
    "O(n^3)": lambda n: float(n) ** 3,
}


# --------------------------------------------------------------------------- #
# Measurement
# --------------------------------------------------------------------------- #


class _NullWriter:
    """Swallows stdout so print()-heavy solutions don't flood the terminal."""

    def __init__(self):
        self.chars = 0

    def write(self, s):
        self.chars += len(s)
        return len(s)

    def flush(self):
        pass


def measure_time(func: Callable, arg: Any, min_total: float = 0.2, max_runs: int = 1000):
    """Best-of-N wall time in seconds (min is the least noisy estimator)."""
    sink = _NullWriter()
    best = math.inf
    spent = 0.0
    runs = 0
    gc.collect()
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        with contextlib.redirect_stdout(sink):
            while runs < max_runs and (runs == 0 or spent < min_total):
                start = time.perf_counter()
                result = func(arg)
                elapsed = time.perf_counter() - start
                best = min(best, elapsed)
                spent += elapsed
                runs += 1
    finally:
        if gc_was_enabled:
            gc.enable()
    return best, result, sink.chars > 0


def measure_memory(func: Callable, arg: Any) -> int:
    """Peak bytes allocated *during* the call (the input itself is not counted)."""
    gc.collect()
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        baseline, _ = tracemalloc.get_traced_memory()
        with contextlib.redirect_stdout(_NullWriter()):
            func(arg)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return max(0, peak - baseline)


# --------------------------------------------------------------------------- #
# Curve fitting
# --------------------------------------------------------------------------- #


@dataclass
class Fit:
    label: str
    exponent: float  # slope of log(y) vs log(n): ~1 means linear, ~2 quadratic
    residuals: dict[str, float] = field(default_factory=dict)


def _linear_fit_error(xs, ys):
    """Least-squares y = a + b*x with b >= 0; returns sum of squared errors."""
    k = len(xs)
    mx, my = sum(xs) / k, sum(ys) / k
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
    b = max(b, 0.0)
    a = my - b * mx
    return sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))


def _loglog_slope(ns, ys):
    pts = [(math.log(n), math.log(y)) for n, y in zip(ns, ys) if n > 0 and y > 0]
    if len(pts) < 2:
        return 0.0
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    return sum((x - mx) * (y - my) for x, y in pts) / sxx if sxx else 0.0


def fit_complexity(ns: list[int], ys: list[float]) -> Fit:
    # Normalise so the residuals are comparable regardless of units.
    scale = max(ys) or 1.0
    ys_n = [y / scale for y in ys]
    errors = {}
    for label, f in COMPLEXITIES.items():
        xs = [f(n) for n in ns]
        top = max(xs) or 1.0
        errors[label] = _linear_fit_error([x / top for x in xs], ys_n)

    best_err = min(errors.values())
    # Prefer the simplest model that's within noise of the best one.
    tolerance = best_err * 1.15 + 1e-4
    label = next(lbl for lbl, err in errors.items() if err <= tolerance)
    return Fit(label, _loglog_slope(ns, ys), errors)


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #


@dataclass
class Sample:
    n: int
    seconds: float
    peak_bytes: int


def fmt_time(s: float) -> str:
    for unit, factor in (("s", 1), ("ms", 1e-3), ("µs", 1e-6)):
        if s >= factor:
            return f"{s / factor:.3f} {unit}"
    return f"{s / 1e-9:.0f} ns"


def fmt_bytes(b: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if b < 1024 or unit == "GB":
            return f"{b:.1f} {unit}" if unit != "B" else f"{int(b)} B"
        b /= 1024
    return f"{b:.1f} GB"


def analyze(
    func: Callable,
    make_input: Callable[[int], Any],
    sizes: list[int],
    *,
    name: str | None = None,
    max_seconds: float = 5.0,
) -> list[Sample]:
    """Profile `func` on make_input(n) for each n in `sizes` and print a report.

    Stops growing n once a single call takes longer than `max_seconds`.
    """
    name = name or getattr(func, "__qualname__", repr(func))
    print(f"\n=== {name} ===")
    print(f"{'n':>10}  {'runtime':>12}  {'peak memory':>12}")

    samples: list[Sample] = []
    printed = False
    last_result = None
    for n in sorted(set(sizes)):
        arg = make_input(n)
        try:
            seconds, last_result, did_print = measure_time(func, arg)
            peak = measure_memory(func, arg)
        except Exception as exc:  # truncated input can break some parsers
            print(f"{n:>10}  skipped ({type(exc).__name__}: {exc})")
            continue
        printed |= did_print
        samples.append(Sample(n, seconds, peak))
        print(f"{n:>10}  {fmt_time(seconds):>12}  {fmt_bytes(peak):>12}")
        if seconds > max_seconds:
            print(f"{'':>10}  (stopping: a single run took over {max_seconds}s)")
            break

    if not samples:
        print("No successful runs.")
        return samples

    full = samples[-1]
    result = repr(last_result)
    if len(result) > 60:
        result = result[:57] + "..."
    print(f"\nLargest input (n={full.n}): runtime {fmt_time(full.seconds)}, "
          f"peak memory {fmt_bytes(full.peak_bytes)}, result = {result}")

    if len(samples) >= 4 and samples[-1].n >= 4 * samples[0].n:
        ns = [s.n for s in samples]
        t = fit_complexity(ns, [s.seconds for s in samples])
        m = fit_complexity(ns, [float(s.peak_bytes) for s in samples])
        print(f"Estimated time complexity:  ~{t.label:<11} (growth exponent ≈ {t.exponent:.2f})")
        print(f"Estimated space complexity: ~{m.label:<11} (growth exponent ≈ {m.exponent:.2f})")
        print("  Estimates are empirical: exponent ≈ 0 → O(1), ≈ 1 → O(n), ≈ 2 → O(n^2).")
        if {t.label, m.label} & {"O(n)", "O(n log n)"}:
            print("  O(n) and O(n log n) look almost identical when measured; "
                  "treat either as 'O(n) or O(n log n)'.")
        if full.seconds < 1e-4:
            print("  Runtimes are tiny, so timing noise may blur the time estimate.")
    else:
        print("Not enough distinct input sizes to estimate complexity "
              "(need ≥ 4 sizes spanning ≥ 4x).")

    if printed:
        print("  Note: the function prints output; that cost is included in the timings.")
    return samples


def geometric_sizes(total: int, points: int = 10, smallest_fraction: float = 1 / 64) -> list[int]:
    lo = max(1, round(total * smallest_fraction))
    if total <= lo:
        return [total]
    ratio = (total / lo) ** (1 / (points - 1))
    return sorted({max(1, round(lo * ratio**i)) for i in range(points)} | {total})


def analyze_text(func: Callable[[str], Any], text: str, **kwargs) -> list[Sample]:
    """Profile a function that takes puzzle-style text, using the first n lines as input n."""
    lines = text.splitlines()
    return analyze(func, lambda n: "\n".join(lines[:n]), geometric_sizes(len(lines)), **kwargs)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def _load_target(target: str) -> list[tuple[str, Callable]]:
    if target.isdigit():
        day = int(target)
        module = importlib.import_module(f".src.puzzles.day{day:02d}", package=PACKAGE)
        return [(f"Day {day} part 1", module.solve_part1), (f"Day {day} part 2", module.solve_part2)]

    path, _, func_name = target.partition(":")
    if not func_name:
        sys.exit("Target must be a day number or path/to/file.py:function_name")
    spec = importlib.util.spec_from_file_location(Path(path).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [(target, getattr(module, func_name))]


def main():
    parser = argparse.ArgumentParser(
        prog="profile",
        description="Measure runtime and memory, and estimate time/space complexity, "
        "by running a solution on growing prefixes of its input.",
    )
    parser.add_argument("target", help="day number, or path/to/file.py:function_name")
    parser.add_argument("part", nargs="?", type=int, choices=[1, 2], help="only profile this part")
    parser.add_argument("--input", help="read input text from this file instead of adventofcode.com")
    parser.add_argument("--example", action="store_true", help="use the puzzle's first example input")
    parser.add_argument("--max-seconds", type=float, default=5.0,
                        help="stop growing n once one call exceeds this (default 5)")
    args = parser.parse_args()

    targets = _load_target(args.target)
    if args.part:
        targets = [targets[args.part - 1]]

    if args.input:
        text = Path(args.input).read_text()
    elif args.target.isdigit():
        from aocd.models import Puzzle

        puzzle = Puzzle(year=YEAR, day=int(args.target))
        text = puzzle.examples[0].input_data if args.example else puzzle.input_data
    else:
        sys.exit("--input is required when profiling a file:function target")

    for name, func in targets:
        analyze_text(func, text, name=name, max_seconds=args.max_seconds)


if __name__ == "__main__":
    main()
