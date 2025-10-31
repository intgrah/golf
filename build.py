import argparse
from pathlib import Path

from config.paths import SOLUTION_DIR
from pipeline import pipeline


def build_task(task_num: int, output_dir: Path) -> str:
    task_name = f"task{task_num:03d}"
    solution_filename = f"{task_name}.py"
    solution_file = SOLUTION_DIR / solution_filename

    if not solution_file.exists():
        raise FileNotFoundError(f"Cannot find {solution_file}")

    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / solution_file.name

    if (
        output_path.exists()
        and solution_file.stat().st_mtime < output_path.stat().st_mtime
    ):
        return output_path.read_text(encoding="latin-1")
    else:
        original_code = solution_file.read_text()
        transformed_code = pipeline.transform(original_code, task_num)
        output_path.write_text(transformed_code, encoding="latin-1")

        return transformed_code


def main() -> None:
    parser = argparse.ArgumentParser(description="Build solutions")
    parser.add_argument(
        "tasks",
        nargs="*",
        type=int,
        help="Task numbers to build (default: all)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="build",
        help="Output directory (default: build)",
    )

    args = parser.parse_args()
    output_dir = Path(args.output)
    tasks = args.tasks or [i + 1 for i in range(400)]

    output_dir.mkdir(exist_ok=True)

    for task_num in tasks:
        try:
            build_task(task_num, output_dir)
        except FileNotFoundError:
            continue


if __name__ == "__main__":
    main()
