import argparse

from config.paths import SOLUTION_DIR


def main() -> None:
    parser = argparse.ArgumentParser(description="Print solution code for a task")
    parser.add_argument("task_num", type=int, help="Task number to print")

    args = parser.parse_args()
    task_num: int = args.task_num

    # Load solution file
    solution_filename = f"task{task_num:03d}.py"
    solution_path = SOLUTION_DIR / solution_filename

    print(solution_path.read_text())


if __name__ == "__main__":
    main()
