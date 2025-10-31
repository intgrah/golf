from typing import Callable


Matrix = list[list[int]]
Example = dict[str, Matrix]
Task = dict[str, list[Example]]
Solution = Callable[[Matrix], Matrix]
