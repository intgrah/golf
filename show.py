import argparse
import json
import traceback

from testing.models import Matrix, Solution, TestCase
from config.paths import TASK_DIR, SOLUTION_DIR
from lib.style import Bg, Bold, Fg, Underline


def print_matrix(matrix: Matrix) -> None:
    colours = {
        0: Bg.DARK_GREY,
        1: Bg.RED,
        2: Bg.GREEN,
        3: Bg.BLUE,
        4: Bg.CYAN,
        5: Bg.MAGENTA,
        6: Bg.YELLOW,
        7: Bg.ORANGE,
        8: Bg.TEAL,
        9: Bg.VIOLET,
    }

    for row in matrix:
        for val in row:
            if type(val) is float and float(val).is_integer() or type(val) is bool:
                val = int(val)
            num = f"{val:2}" if val != 0 else "  "
            try:
                print(f"{colours[val]}{num}{Bg.RESET}", end="")
            except Exception:
                print(f"{Bg.WHITE}{num}{Bg.RESET}", end="")
        print()


def dimension(matrix: Matrix) -> str:
    if matrix:
        return f"{len(matrix)}x{len(matrix[0])}"
    else:
        return "0x0"


def print_example(
    example: dict,
    label: str | None = None,
    solution: Solution | None = None,
) -> None:
    input_matrix = example["input"]
    output_matrix = example["output"]
    error = ""

    if solution is not None:
        # Create a TestCase and verify it
        tc = TestCase(0, "train", SOLUTION_DIR, input_matrix, output_matrix)
        # Override get_cached_solution to use our already loaded solution
        tc.get_cached_solution = lambda: solution
        result = tc.verify()
        if result.passed:
            return
        if result.error:
            error = "".join(
                traceback.format_exception(
                    type(result.error), result.error, result.error.__traceback__
                )
            )

    if label is not None:
        print(f"{Bold.ON}{Underline.ON}{label}{Underline.RESET}{Bold.RESET}")
        print()

    print(f"Input ({dimension(input_matrix)}):")
    print()
    print_matrix(input_matrix)
    print()

    print(f"Expected ({dimension(output_matrix)}):")
    print()
    print_matrix(output_matrix)
    print()

    if solution is not None:
        got_matrix = result.got_matrix

        if error:
            print(error)
        elif got_matrix is not None:
            print(f"Got ({dimension(got_matrix)}):")
            print()
            print_matrix(got_matrix)
            print()

        if result.error:
            print(f"{Bold.ON}{Fg.RED}Error{Fg.RESET}{Bold.RESET}")
        elif result.passed:
            print(f"{Bold.ON}{Fg.GREEN}Pass{Fg.RESET}{Bold.RESET}")
        else:
            print(f"{Bold.ON}{Fg.RED}Fail{Fg.RESET}{Bold.RESET}")
        print()


def print_task(
    task: dict,
    solution: Solution | None = None,
    train_index: int | None = None,
    test_index: int | None = None,
    arc_gen_index: int | None = None,
    show_all: bool = False,
    testcase="",
) -> None:
    examples: list[tuple[str, dict]] = []

    # Add train examples
    if show_all:
        for i, example in enumerate(task["train"]):
            examples.append((f"Train {i + 1}", example))
    elif train_index is not None:
        idx = train_index - 1  # Convert to 0-indexed
        if 0 <= idx < len(task["train"]):
            examples.append((f"Train {train_index}", task["train"][idx]))

    # Add test examples
    if show_all:
        for i, example in enumerate(task["test"]):
            examples.append((f"Test {i + 1}", example))
    elif test_index is not None:
        idx = test_index - 1  # Convert to 0-indexed
        if 0 <= idx < len(task["test"]):
            examples.append((f"Test {test_index}", task["test"][idx]))

    # Add arc-gen examples
    if "arc-gen" in task:
        if show_all:
            for i, example in enumerate(task["arc-gen"]):
                examples.append((f"ARC-Gen {i + 1}", example))
        elif arc_gen_index is not None:
            idx = arc_gen_index - 1  # Convert to 0-indexed
            if 0 <= idx < len(task["arc-gen"]):
                examples.append((f"ARC-Gen {arc_gen_index}", task["arc-gen"][idx]))

    for i, (label, example) in enumerate(examples):
        if not testcase or label == testcase:
            print_example(example, label=label, solution=solution)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Show task examples or debug with solution"
    )
    parser.add_argument("task_num", type=int, help="Task number to show")
    parser.add_argument(
        "--debug",
        "-d",
        action="store_true",
        help="Run solution and show failing cases",
    )
    parser.add_argument(
        "--train",
        type=int,
        metavar="N",
        help="Show the Nth training example",
    )
    parser.add_argument(
        "--test",
        type=int,
        metavar="N",
        help="Show the Nth test example",
    )
    parser.add_argument(
        "--arc-gen",
        type=int,
        metavar="N",
        help="Show the Nth arc-gen example",
    )
    parser.add_argument(
        "--testcase",
        type=str,
        help="Name of testcase to run",
    )

    args = parser.parse_args()
    task_num: int = args.task_num
    debug: bool = args.debug
    train: int | None = args.train
    test: int | None = args.test
    arc_gen: int | None = args.arc_gen
    testcase: str = args.testcase

    # If no specific cases are selected, show all
    show_all = train is None and test is None and arc_gen is None

    # Load task data directly
    task_filename = f"task{task_num:03d}.json"
    task_path = TASK_DIR / task_filename
    with open(task_path) as f:
        task = json.load(f)

    # Use TestCase to get solution if debugging
    if debug:
        test_case = TestCase(task_num, "train", SOLUTION_DIR, [], [])
        solution = test_case.load_solution()
    else:
        solution = None

    print_task(
        task,
        solution=solution,
        train_index=train,
        test_index=test,
        arc_gen_index=arc_gen,
        show_all=show_all,
        testcase=testcase,
    )


if __name__ == "__main__":
    main()
