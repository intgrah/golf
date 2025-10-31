from show import print_matrix, dimension
from typing import Any


def is_iterable(x):
    try:
        iter(x)
        return True
    except TypeError:
        return False


def debug(*args) -> Any:
    *args, matrix = args
    og = matrix
    if isinstance(matrix, str) or not is_iterable(matrix):
        print(*args, matrix)
        return matrix
    matrix = list(matrix)
    if len(matrix) == 0:
        nd = 0
    elif not is_iterable(matrix[0]):
        nd = 1
    else:
        matrix = [list(r) for r in matrix]
        nd = 2
    print(*args, f"(size {len(matrix) if nd <= 1 else dimension(matrix)})")
    if nd:
        print_matrix([matrix] if nd == 1 else matrix)
    else:
        print("[]")
    return og
