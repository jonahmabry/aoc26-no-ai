from ..utils import parse_data


def square_no_rotate(data: str):
    count = 0

    for (row, line) in enumerate(data): #row
        for (col, char) in enumerate(line): #col
            if data[row][col] == '#': # Finding upper left corner
                #print(row, col)
                for (i, j) in enumerate(line[col+1:]): # Finding upper right corner
                    if j == '#':
                        #print("UR", row, col+i+1)
                        size = i+1
                        if row+size < len(data) and col+size < len(data[row]) and data[row+size][col] == '#' and data[row+size][col+size] == '#':
                            count += 1

    return count

def square_rotate(data: str):
    count = 0

    for (row, line) in enumerate(data): #row
        for (col, char) in enumerate(line): #col
            if data[row][col] == '#': # Finding upper left corner
                #print(row, col)
                for (row2, line2) in enumerate(data[row+1:]):
                    for (col2, char2) in enumerate(line2[col+1:]): # Finding upper right corner
                        if char2 == '#':
                            y,x = (row2+1, col2+1)
                            #print("UR", (row+y, col+x), (x,y)) #UR 2 4 (2, 2) -> ul = (0,2), ur = (2,4), bl = (2,0), br = (4,2)
                            bl = (row+x, col-y)              #       (3, 1)    ul = (0,1), ur = (1,4), bl = (3,0), br = (4,3)
                            br = (row+x+y, col+x-y)      #bl = (ul+x, ul-y)), br = (ul+x+y, ul+x-y)
                            #print(bl, br)
                            if br[0] < len(data) and 0 <= bl[1]  and data[bl[0]][bl[1]] == '#' and data[br[0]][br[1]] == '#':
                                #print("Count")
                                count += 1

    return count


def solve_part1(data: str):
    input_data = parse_data(data)
    #print(input_data)

    return square_no_rotate(input_data)


def solve_part2(data: str):
    input_data = parse_data(data)
    #input_data = ['.#...', '....#', '.....', '#....', '...#.']
    """
    for i in input_data:
        for j in i:
            print(j, end="")
        print()
    """

    total = square_no_rotate(input_data)
    total += square_rotate(input_data)
    # (0,2) (1,4) ur = down 1 right 2
    # (2,1) (3,3) bl = down 2 left 1
    # br = down 3 right 1

    return total
