from ..utils import parse_data


def solve_part1(data: str):
    input_data = parse_data(data)
    #print(input_data)

    vals = {}

    for val in input_data:
        if val in vals:
            vals[val] += 1
        else:
            vals[val] = 1

    total = 1

    for i in range(3):
        v = 0
        k = None

        for val in vals:
            if vals[val] > v:
                v = vals[val]
                k = val

        del vals[k]
        total *= int(k)

    return total


def solve_part2(data: str):
    input_data = parse_data(data)
    #print(input_data)

    vals = {}

    for val in input_data:
        if val in vals:
            vals[val] += 1
        else:
            vals[val] = 1

    total = 1

    for i in range(3):
        v = max(vals.values())
        k = None

        for val in vals:
            if vals[val] < v:
                v = vals[val]
                k = val

        del vals[k]
        total *= int(k)

    return total
