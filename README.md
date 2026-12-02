# Advent of Code 2026

## Setup

### Install dependencies

    uv sync

### Login to advent of code

    Go to: https://adventofcode.com/ and login with your account

### Get AOC token from browser cache

1) Open Chrome DevTools > Application > Cookies
2) Copy the value of the `session` cookie

![session-cookie.png](session-cookie.png)

3) Save it where `advent-of-code-data` looks for it:

       mkdir -p ~/.config/aocd
       echo "<session-cookie-value>" > ~/.config/aocd/token

   (Alternatively, export `AOC_SESSION=<session-cookie-value>`.)

### Generate all files using the template

    uv run generate

Existing day files are never overwritten, so this is safe to re-run.

## Usage

Puzzle input is downloaded from adventofcode.com on first use and cached in `~/.config/aocd/`.
If no day is given, today's date is used.

### Test solution against the examples

    uv run test [DAY] [PART]

### Solve puzzle (submits the answer)

    uv run solve [DAY] [PART]

### Profile a solution (runtime, memory, estimated Big-O)

    uv run profile [DAY] [PART]
    uv run profile [DAY] --example
    uv run profile path/to/file.py:function --input data.txt

This runs the solution on the first n lines of the input for increasing n, then reports
runtime and peak memory at each size, plus the best-fitting time and space complexity
(O(1), O(log n), O(n), O(n log n), O(n^2) or O(n^3)). The complexity is an estimate from
measurements, not a proof. It also assumes the first n lines of the input are a valid
input, which isn't true for every puzzle.

To profile any function on generated inputs from Python:

    from aoc26.profiler import analyze
    analyze(my_func, lambda n: list(range(n)), sizes=[1_000, 2_000, 4_000, 8_000, 16_000])
