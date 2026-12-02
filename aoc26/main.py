import importlib
import sys
from datetime import datetime

from aocd.models import Puzzle

YEAR = 2026
START_DAY = 1
END_DAY = 12

PACKAGE = __name__.split(".")[0]


def get_puzzle(day):
    # Dynamically import the day's module
    module_name = f".src.puzzles.day{day:02d}"
    day_module = importlib.import_module(module_name, package=PACKAGE)

    # Fetches (and caches) input data using the advent-of-code-data library
    puzzle = Puzzle(year=YEAR, day=int(day))
    print(f"{YEAR} Day {day}:")
    return day_module, puzzle


def solve_day(day, part=0):
    day_module, puzzle = get_puzzle(day)

    if part == 1 and puzzle.answered_a:
        print("Part 1")
        print(f"  submitted: {puzzle.answer_a}")
        print(f"  rerunning: {day_module.solve_part1(puzzle.input_data)}")

    elif not puzzle.answered_a:
        answer_a = day_module.solve_part1(puzzle.input_data)
        print(f"  Part 1: {answer_a}")
        if answer_a is not None:
            puzzle.answer_a = answer_a

    elif not puzzle.answered_b:
        answer_b = day_module.solve_part2(puzzle.input_data)
        print(f"  Part 1: {puzzle.answer_a}")
        print(f"  Part 2: {answer_b}")
        if answer_b is not None:
            puzzle.answer_b = answer_b

    else:
        print("Already answered!")
        print("Part 1")
        print(f"  submitted: {puzzle.answer_a}")
        print(f"  rerunning: {day_module.solve_part1(puzzle.input_data)}")
        print("")
        print("Part 2")
        print(f"  submitted: {puzzle.answer_b}")
        print(f"  rerunning: {day_module.solve_part2(puzzle.input_data)}")


def test_day(day, part=0):
    day_module, puzzle = get_puzzle(day)

    if part == 0:
        part = 1 if not puzzle.answered_a else 2

    for i, example in enumerate(puzzle.examples):
        print(f"Example {i}:")
        solver = day_module.solve_part1 if part == 1 else day_module.solve_part2
        expected = example.answer_a if part == 1 else example.answer_b

        answer = solver(example.input_data)
        print(f"  Part {part}: {answer}")
        if expected:
            print(f"  Expected: {expected}")
            assert str(answer) == expected, f"Part {part} answer does not match"
        else:
            print(f"  Missing part {part} example answer")


def _parse_args():
    if len(sys.argv) > 1 and all(a.isdigit() for a in sys.argv[1:]):
        return [int(a) for a in sys.argv[1:]]
    return [datetime.today().day]


def solve():
    solve_day(*_parse_args())


def test():
    test_day(*_parse_args())


if __name__ == "__main__":
    solve()
