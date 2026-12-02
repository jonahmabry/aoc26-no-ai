from ..utils import parse_data


def solve_part1(data: str):
    input_data = parse_data(data)
    print(input_data)

    waypoint = ['r', 'o', 'y', 'g', 'b', 'v', 'r', 'o', 'y', 'g', 'b', 'v']
    pos = 0
    distance = 0

    # waypoint.index('b', 2) = 1    distance = 1
    # waypoint.index('o') = 1       pos = 1 ('o')

    for c in input_data[0]:
        distance += waypoint.index(c, pos + 1) - pos # how far away from the cur pos is the char we are looking for
        pos = waypoint.index(c)

    return distance


def solve_part2(data: str):
    input_data = parse_data(data)
    print(input_data)

    waypoint = ['r', 'o', 'y', 'g', 'b', 'v', 'r', 'o', 'y', 'g', 'b', 'v']
    pos = 0
    distance = 0

    rearranged = 'r' * input_data[0].count('r') + 'v' * input_data[0].count('v') + 'b' * input_data[0].count('b') + 'g' * input_data[0].count('g') + 'y' * input_data[0].count('y') + 'o' * input_data[0].count('o')

    for c in rearranged:
        distance += waypoint.index(c, pos + 1) - pos # how far away from the cur pos is the char we are looking for
        pos = waypoint.index(c)

    return distance
