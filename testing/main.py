import argparse
import json
from multiprocess import cpu_count, Pool
import os
from pathlib import Path
from platform import python_version
import subprocess

import build
from config.paths import BUILD_DIR, SOLUTION_DIR, TASK_DIR
from testing import spreadsheet, reporter
from .models import TaskResult, TestCase
from .cache import Cache


def main() -> None:
    assert python_version() == "3.11.13"
    cpus = cpu_count()

    parser = argparse.ArgumentParser(description="Test solutions")
    parser.add_argument(
        "tasks",
        nargs="*",
        type=int,
        help="Task numbers to test (default: all)",
    )
    parser.add_argument(
        "--dir",
        "-d",
        default=str(BUILD_DIR),
        help=f"Solution directory (default: {BUILD_DIR})",
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=cpus,
        help="Number of workers (default: {cpus})",
    )

    # Sorting options
    sort_group = parser.add_mutually_exclusive_group()
    sort_group.add_argument(
        "--sort",
        "-s",
        dest="sort",
        action="store_true",
        help="Sort by byte count",
    )
    sort_group.add_argument(
        "--sort-modified",
        "-S",
        dest="sort_modified",
        action="store_true",
        help="Sort by git modification time",
    )
    sort_group.add_argument(
        "--gold-delta",
        "-g",
        dest="sort_gold_delta",
        action="store_true",
        help="Sort by delta from gold solution in bytes",
    )
    sort_group.add_argument(
        "--percent-delta",
        "-P",
        dest="sort_percent_delta",
        action="store_true",
        help="Sort by percentage delta from gold solution (delta/gold)",
    )
    sort_group.add_argument(
        "--beaten",
        "-b",
        dest="sort_beaten",
        action="store_true",
        help="Sort by number of people who have beaten your score",
    )

    parser.add_argument(
        "--reverse",
        "-r",
        dest="reverse",
        action="store_true",
        help="Reverse the sort order",
    )

    # Filtering options
    parser.add_argument(
        "--failing",
        "-f",
        dest="include_failing",
        action="store_true",
        help="Include failing tasks",
    )
    parser.add_argument(
        "--passing",
        "-p",
        dest="include_passing",
        action="store_true",
        help="Include passing tasks",
    )
    parser.add_argument(
        "--missing",
        "-m",
        dest="include_missing",
        action="store_true",
        help="Include missing tasks",
    )

    parser.add_argument(
        "--force",
        dest="force",
        action="store_true",
        help="Force re-run tests, ignoring cache",
    )
    parser.add_argument(
        "--hide-scores",
        "-H",
        dest="hide_scores",
        action="store_true",
        help="Hide gold and diamond scores",
    )

    # Parse arguments
    args = parser.parse_args()

    tasks: list[int] = args.tasks or [i + 1 for i in range(400)]
    solution_dir: Path = Path(args.dir)
    num_workers: int = args.jobs
    use_cache: bool = not args.force
    hide_scores: bool = args.hide_scores

    # Default to including all if no filter specified
    if (
        not args.include_failing
        and not args.include_passing
        and not args.include_missing
    ):
        include_failing = include_passing = include_missing = True
    else:
        include_failing = args.include_failing
        include_passing = args.include_passing
        include_missing = args.include_missing

    # Get git timestamps
    git_timestamps = {}
    result = subprocess.run(
        [
            "git",
            "log",
            "--format=%ct",
            "--name-only",
            "--",
            str(SOLUTION_DIR),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        lines = result.stdout.strip().split("\n")
        current_timestamp = None
        for line in lines:
            if line.isdigit():
                current_timestamp = int(line)
            elif line and current_timestamp:
                # Extract task number from filename
                filename = Path(line).name
                if filename.startswith("task") and filename.endswith(".py"):
                    task_num = int(filename[4:7])
                    if (
                        task_num not in git_timestamps
                        or current_timestamp > git_timestamps[task_num]
                    ):
                        git_timestamps[task_num] = current_timestamp

    if solution_dir == BUILD_DIR:

        def build_task_wrapper(task_num: int):
            build.build_task(task_num, solution_dir)

        with Pool(processes=num_workers) as pool:
            print(f"Building {len(tasks)} tasks...")
            for i, _ in enumerate(pool.imap(build_task_wrapper, tasks)):
                print(
                    f"\rBuild progress: {i + 1}/{len(tasks)} ({100 * (i + 1) // len(tasks)}%)",
                    end="",
                    flush=True,
                )
            print()

    # Get byte counts
    byte_counts = {}
    for task_num in tasks:
        original_path = SOLUTION_DIR / f"task{task_num:03d}.py"
        if not original_path.exists():
            byte_counts[task_num] = 100000
            continue

        solution_path = solution_dir / f"task{task_num:03d}.py"
        if solution_path.exists():
            byte_counts[task_num] = os.path.getsize(solution_path)
        else:
            byte_counts[task_num] = 100000

    # Load competition data
    competition_data = spreadsheet.get_spreadsheet()

    # Calculate gold deltas, percentage deltas, and beaten counts
    gold_deltas = {}
    percent_deltas = {}
    beaten_counts = {}
    for task_num in tasks:
        solution_bytes = byte_counts.get(task_num, 100000)
        if solution_bytes == 100000:
            gold_deltas[task_num] = 100000
            percent_deltas[task_num] = 100000
            beaten_counts[task_num] = 100000
        elif task_num not in competition_data:
            gold_deltas[task_num] = 100000
            percent_deltas[task_num] = 100000
            beaten_counts[task_num] = 100000
        else:
            task_data = competition_data[task_num]
            if not task_data.scores:
                gold_deltas[task_num] = 100000
                percent_deltas[task_num] = 100000
                beaten_counts[task_num] = 100000
            else:
                gold_bytes = task_data.scores[0][0]
                gold_deltas[task_num] = solution_bytes - gold_bytes
                percent_deltas[task_num] = (
                    (solution_bytes - gold_bytes) / gold_bytes
                    if gold_bytes > 0
                    else 100000
                )
                beaten_counts[task_num] = sum(
                    1 for score in task_data.all_scores if score < solution_bytes
                )

    # Sort tasks
    if args.sort:
        sort_key = byte_counts.get
    elif args.sort_modified:
        sort_key = git_timestamps.get
    elif args.sort_gold_delta:
        sort_key = gold_deltas.get
    elif args.sort_percent_delta:
        sort_key = percent_deltas.get
    elif args.sort_beaten:
        sort_key = beaten_counts.get
    else:
        sort_key = None

    tasks.sort(key=sort_key, reverse=args.reverse)

    cache = Cache() if use_cache else None
    task_results: dict[int, TaskResult] = {}
    test_cases: list[TestCase] = []
    solution_hashes: dict[int, str] = {}

    for task_num in tasks:
        task_name = f"task{task_num:03d}"
        task_filename = f"{task_name}.py"
        solution_path = solution_dir / task_filename

        if not solution_path.exists():
            continue

        solution_hash = Cache.compute_hash(solution_path)
        solution_hashes[task_num] = solution_hash

        if cache and cache.has(task_num, solution_hash):
            task_json_filename = f"task{task_num:03d}.json"
            task_path = TASK_DIR / task_json_filename
            with open(task_path) as f:
                task_data_dict = json.load(f)

            train_examples = task_data_dict["train"]
            test_examples = task_data_dict["test"]
            arc_gen_examples = task_data_dict["arc-gen"]

            arc_agi_total = len(train_examples) + len(test_examples)
            arc_gen_total = len(arc_gen_examples)

            task_results[task_num] = TaskResult(
                cached=True,
                arc_agi_correct=arc_agi_total,
                arc_agi_total=arc_agi_total,
                arc_gen_correct=arc_gen_total,
                arc_gen_total=arc_gen_total,
            )
            continue
        else:
            task_filename = f"task{task_num:03d}.json"
            task_path = TASK_DIR / task_filename

            with open(task_path) as f:
                task_data_dict = json.load(f)

            train_examples = task_data_dict["train"]
            test_examples = task_data_dict["test"]
            arc_gen_examples = task_data_dict["arc-gen"]

            arc_agi_total = len(train_examples) + len(test_examples)
            arc_gen_total = len(arc_gen_examples)

            task_results[task_num] = TaskResult(
                cached=False,
                arc_agi_correct=0,
                arc_agi_total=arc_agi_total,
                arc_gen_correct=0,
                arc_gen_total=arc_gen_total,
            )

            for example_group, task_group in [
                (train_examples, "arc-agi"),
                (test_examples, "arc-agi"),
                (arc_gen_examples, "arc-gen"),
            ]:
                for example in example_group:
                    test_cases.append(
                        TestCase(
                            task_num,
                            task_group,
                            solution_dir,
                            example["input"],
                            example["output"],
                        )
                    )

    if len(tasks) == 1:
        task_num = tasks[0]
        original_path = SOLUTION_DIR / f"task{task_num:03d}.py"
        original_size = original_path.stat().st_size
        built_path = solution_dir / f"task{task_num:03d}.py"
        built_size = built_path.stat().st_size
        if original_size != built_size:
            print(f"{original_size} bytes → {built_size} bytes")

    with Pool(processes=num_workers) as pool:
        print(f"Running {len(test_cases)} test cases...")
        results = []
        for i, result in enumerate(pool.imap(TestCase.verify, test_cases)):
            results.append(result)
            if (i + 1) % 10 == 0 or i + 1 == len(test_cases):
                print(
                    f"\rProgress: {i + 1}/{len(test_cases)} ({100 * (i + 1) // len(test_cases)}%)",
                    end="",
                    flush=True,
                )
        test_case_results = results
    print()

    for test_case_result in test_case_results:
        if test_case_result.passed:
            if test_case_result.task_group == "arc-agi":
                task_results[test_case_result.task_num].arc_agi_correct += 1
            elif test_case_result.task_group == "arc-gen":
                task_results[test_case_result.task_num].arc_gen_correct += 1
            else:
                assert False

    # Add passing solutions to cache
    if cache:
        for task_num, task_result in task_results.items():
            if task_result.passed and task_num in solution_hashes:
                cache.add(task_num, solution_hashes[task_num])
        cache.save()

    # Build complete task_results list for display
    complete_task_results = []
    for task_num in tasks:
        solution_bytes = byte_counts[task_num]
        if task_num in task_results:
            result = task_results[task_num]
            complete_task_results.append(
                (
                    task_num,
                    (
                        (result.arc_agi_correct, result.arc_agi_total),
                        (result.arc_gen_correct, result.arc_gen_total),
                    ),
                    solution_bytes,
                )
            )
        elif solution_bytes == 100000:
            if include_missing:
                complete_task_results.append((task_num, None, 0, 0))

    # Apply filters based on task_results
    filtered_task_results = []
    for item in complete_task_results:
        task_num, result, solution_bytes = item
        if result:
            (arc_agi_correct, arc_agi_total), (arc_gen_correct, arc_gen_total) = result
            task_correct = (
                arc_agi_correct == arc_agi_total and arc_gen_correct == arc_gen_total
            )
            if (task_correct and include_passing) or (
                not task_correct and include_failing
            ):
                filtered_task_results.append(item)
        elif include_missing:
            filtered_task_results.append(item)

    # Print task_results
    reporter.print_results(
        filtered_task_results,
        git_timestamps,
        competition_data,
        hide_scores,
        percent_deltas,
    )


if __name__ == "__main__":
    main()
