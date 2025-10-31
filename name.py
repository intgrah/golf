import argparse
import ast
import copy
import json
import keyword
import random
import re
import warnings
import numpy
from pathlib import Path
from multiprocessing import Process, Queue

import zopfli.zlib

from config.paths import SOLUTION_DIR, TASK_DIR


EXEC_TIMEOUT_SECONDS = 10


def _run_p_subprocess(code: str, input_matrix, queue: Queue) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        namespace = {}
        exec(code, namespace)
        p_func = namespace.get("p")
        if not callable(p_func):
            queue.put(("error", "no_p"))
            return
        try:
            result = p_func(copy.deepcopy(input_matrix))
            queue.put(("ok", result))
        except Exception as e:
            queue.put(("error", str(e)))


def _call_p_with_timeout(code: str, input_matrix, timeout: float):
    q: Queue = Queue(1)
    proc = Process(target=_run_p_subprocess, args=(code, input_matrix, q))
    proc.daemon = True
    proc.start()
    proc.join(timeout)
    if proc.is_alive():
        proc.kill()
        proc.join()
        return ("timeout", None)
    try:
        status, payload = q.get_nowait()
        if status == "ok":
            return ("ok", payload)
        return ("error", None)
    except Exception:
        return ("error", None)


def extract_variables(code: str) -> set[str]:
    tree = ast.parse(code)
    builtins = {
        "Counter",
        "next",
        "int",
        "chain",
        "enumerate",
        "combinations",
        "product",
        "str",
        "abs",
        "exec",
        "len",
        "min",
        "max",
        "range",
        "set",
        "any",
        "filter",
        "list",
        "map",
        "sum",
        "tuple",
        "zip",
        "all",
        "sorted",
        "eval",
        "divmod",
        "iter",
        "slice",
        "re",
    }
    return {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name)
        and node.id not in keyword.kwlist
        and node.id not in builtins
    }


def create_template(code: str, variables: set[str]) -> str:
    template = code
    for name in sorted(variables, key=len, reverse=True):
        template = re.sub(r"\b" + re.escape(name) + r"\b", f"##{name}##", template)
    return (
        template.replace("def ##p##", "def p")
        .replace("##p##=lambda", "p=lambda")
        .replace("##f##'", "f'")
        .replace('##f##"', 'f"')
    )


def apply_mapping(template: str, variables: list[str], mapping: dict[str, str]) -> str:
    result = template
    for var in variables:
        result = result.replace(f"##{var}##", mapping[var])
    return result


def verify_output(got_matrix, expected_matrix) -> bool:
    """Verify output using same logic as testing/models.py"""
    try:
        result_json = json.dumps(got_matrix)
        result_json = result_json.replace("true", "1").replace("false", "0")
        if re.search(r"[^0-9,\[\]\s\.]", result_json):
            return False
        result = json.loads(result_json)
        user_output = numpy.array(result)
        label_output = numpy.array(expected_matrix)
        return numpy.array_equal(user_output, label_output)
    except (ValueError, TypeError):
        return False


def score_code(code: str, examples: list, overhead: int) -> tuple[int, int, int] | None:
    """Score code, returning (base, penalty, total) or None if code fails"""
    try:
        for idx, example in examples:
            status, result = _call_p_with_timeout(
                code, example["input"], EXEC_TIMEOUT_SECONDS
            )
            if status != "ok":
                return None
            if not verify_output(result, example["output"]):
                return None

        code_bytes = code.encode()
        code_bytes = re.sub(
            b"^\t+",
            lambda m: b" " * len(m.group(0)),
            code_bytes,
            flags=re.MULTILINE,
        )
        compressed = zopfli.zlib.compress(code_bytes)
        penalty = sum(compressed.count(c) for c in [b"\\", b"\0", b"\n", b"\r"]) + min(
            compressed.count(b"'"), compressed.count(b'"')
        )

        return len(compressed), penalty, overhead + len(compressed) + penalty
    except Exception:
        return None


def validate_code(code: str, all_examples: list) -> tuple | None:
    """Validate code, returning (idx, example) if it fails, or None if it passes"""
    try:
        for idx, example in all_examples:
            status, result = _call_p_with_timeout(
                code, example["input"], EXEC_TIMEOUT_SECONDS
            )
            if status != "ok":
                return idx, example
            if not verify_output(result, example["output"]):
                return idx, example
        return None
    except Exception:
        return all_examples[0] if all_examples else None


def build_weight_map(alphabet: str | dict[str, int]) -> dict[str, int]:
    if isinstance(alphabet, str):
        return {ch: 1 for ch in alphabet}
    weights: dict[str, int] = {}
    for ch, w in alphabet.items():
        if isinstance(ch, str) and len(ch) == 1:
            try:
                wi = int(w)
                if wi > 0:
                    weights[ch] = wi
            except Exception:
                pass
    return weights


def weighted_sample_without_replacement(
    weights_map: dict[str, int], k: int
) -> list[str]:
    items = [(ch, int(w)) for ch, w in weights_map.items() if int(w) > 0]
    if not items or k <= 0:
        return []
    k = min(k, len(items))
    selected: list[str] = []
    for _ in range(k):
        total = sum(w for _, w in items)
        if total <= 0:
            break
        r = random.uniform(0, total)
        acc = 0.0
        idx = 0
        for i, (ch, w) in enumerate(items):
            acc += w
            if r <= acc:
                idx = i
                break
        selected.append(items[idx][0])
        del items[idx]
    return selected


def optimise_names(
    code: str,
    task_num: int,
    iterations: int = 4000,
    overhead: int = 60,
    # alphabet: dict[str, int] = {
    #     "a":1,"b":1,"c":1,"d":1,"e":1.5,
    #     "f":1,"g":1,"h":1,"i":1.5,"j":1,
    #     "k":1,"l":1.5,"m":1,"n":1.5,"o":1.5,
    #     "p":1.5,"q":1,"r":1.5,"s":1,"t":1,
    #     "u":1,"v":1,"w":1,"x":1,"y":1,"z":1,
    # },
    #alphabet = "enirfotudlmacsh",
    alphabet="abcdefghijklmnopqrstuvwxyz",
    # alphabet: dict[str, int] = {
    #     "w": 1,
    #     "e": 1,
    #     "r": 1,
    #     "t": 1,
    #     "u": 1,
    #     "i": 1,
    #     "o": 1,
    #     "p": 1,
    #     "a": 1,
    #     "s": 1,
    #     "d": 1,
    #     "f": 1,
    #     "g": 1,
    #     "h": 1,
    #     "k": 1,
    #     "l": 1,
    #     "z": 1,
    #     "c": 1,
    #     "b": 1,
    #     "n": 1,
    #     "m": 1,
    # },
    # alphabet: str | dict[str, int] = {"e":1,"r":1,"t":1,"u":1,"i":1,"o":1,"p":1,"a":1,"s":1,"l":1,"n":1,"m":1},
    verbose: bool = False,
    no_validate: bool = False,
    distinct: bool = False,
) -> str:
    task_path = TASK_DIR / f"task{task_num:03d}.json"
    with open(task_path) as f:
        task_data = json.load(f)

    all_examples = list(
        enumerate(
            task_data.get("train", [])
            + task_data.get("test", [])
            + task_data.get("arc-gen", [])
        )
    )

    if not no_validate:
        if verbose:
            print("Running initial validation...")
        if validate_code(code, all_examples) is not None:
            print("ERROR: Initial code fails validation")
            return code

    variables = extract_variables(code)
    if not variables:
        if verbose:
            print("No variables to optimise")
        return code

    template = create_template(code, variables)
    var_list = sorted(variables)

    if verbose:
        print(f"Initial variables: {var_list}")

    checked_examples = [all_examples[0]]
    checked_ids = {0}

    initial_score = score_code(code, checked_examples, overhead)
    if initial_score is None:
        print("ERROR: Initial code fails validation (see above for error)")
        return code

    initial_base, initial_penalty, initial_total = initial_score

    best_code = code
    best_base, best_penalty, best_total = initial_base, initial_penalty, initial_total

    last_good_code = code
    last_good_base, last_good_penalty, last_good_total = (
        initial_base,
        initial_penalty,
        initial_total,
    )

    if verbose:
        print(
            f"Initial size: {initial_total} (Base: {initial_base}, Penalty: {initial_penalty})"
        )

    rebase_interval = 500
    next_rebase = 500
    alphabet_weights = build_weight_map(alphabet)

    try:
        for i in range(iterations):
            if verbose:
                print(
                    f"\rProblem: {task_num} | Iteration {i + 1}/{iterations} | Best: {best_total} | Initial: {initial_total}",
                    end="",
                    flush=True,
                )

            if i > 0 and i >= next_rebase:
                rebase_interval = int(rebase_interval * 1.3)
                next_rebase += rebase_interval

                if not no_validate:
                    if verbose:
                        print(f"\nRebase at iter {i}: Validating best solution...")

                    failing = validate_code(best_code, all_examples)
                    if failing:
                        fail_id, _ = failing
                        if verbose:
                            print(f"Validation FAILED on example #{fail_id}, reverting")
                        best_code = last_good_code
                        best_base, best_penalty, best_total = (
                            last_good_base,
                            last_good_penalty,
                            last_good_total,
                        )

                        if fail_id not in checked_ids:
                            checked_ids.add(fail_id)
                            checked_examples = [
                                ex for ex in all_examples if ex[0] in checked_ids
                            ]
                            if verbose:
                                print(
                                    f"Added example #{fail_id} to test set ({len(checked_examples)} total)"
                                )
                    else:
                        last_good_code = best_code
                        last_good_base, last_good_penalty, last_good_total = (
                            best_base,
                            best_penalty,
                            best_total,
                        )

                    variables = extract_variables(best_code)
                    template = create_template(best_code, variables)
                    var_list = sorted(variables)

            if not var_list:
                continue

            if distinct:
                new_names_full = weighted_sample_without_replacement(
                    alphabet_weights, len(var_list)
                )
                if len(new_names_full) < len(var_list):
                    continue
                trial_mapping = dict(zip(var_list, new_names_full))
            else:
                trial_mapping = {var: var for var in var_list}
                num_changes = random.randint(1, min(6, len(var_list)))
                vars_to_change = random.sample(var_list, k=num_changes)

                new_names = weighted_sample_without_replacement(
                    alphabet_weights, num_changes
                )
                for var, new_name in zip(vars_to_change, new_names):
                    trial_mapping[var] = new_name

            trial_code = apply_mapping(template, var_list, trial_mapping)
            trial_score = score_code(trial_code, checked_examples, overhead)

            if trial_score is None:
                continue

            trial_base, trial_penalty, trial_total = trial_score

            if trial_total <= best_total:
                best_code = trial_code
                best_base, best_penalty = trial_base, trial_penalty
                if trial_total < best_total and verbose:
                    print(
                        f"\nNew best: {trial_total} (Base: {trial_base}, Penalty: {trial_penalty}) @{i + 1}"
                    )
                best_total = trial_total
    except KeyboardInterrupt:
        if verbose:
            print(f"\n\nInterrupted at iteration {i + 1}/{iterations}")
            print(
                f"Current best: {best_total} (Base: {best_base}, Penalty: {best_penalty})"
            )
        # Use the best solution found so far

    if not no_validate:
        if verbose:
            print("\nFinal validation...")
        if validate_code(best_code, all_examples) is not None:
            if verbose:
                print("WARNING: Best code failed final validation, using last good")
            return last_good_code

    if verbose:
        print(f"Final size: {best_total} (Base: {best_base}, Penalty: {best_penalty})")
        print(f"Improvement: {initial_total - best_total} bytes")

    return best_code


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Optimise variable names in solution to minimise compressed size"
    )
    parser.add_argument(
        "task_num",
        type=int,
        help="Task number to optimise",
    )
    parser.add_argument(
        "-i",
        "--iterations",
        type=int,
        default=4000,
        help="Number of optimisation iterations (default: 4000)",
    )
    parser.add_argument(
        "-w",
        "--write",
        action="store_true",
        help="Write result to solution file (default: print to stdout)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file (requires --write)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print progress information",
    )
    parser.add_argument(
        "--overhead",
        type=int,
        default=60,
        help="Compression overhead bytes (default: 60)",
    )
    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip validation checks (faster but may produce invalid solutions)",
    )
    parser.add_argument(
        "-d",
        "--distinct",
        action="store_true",
        help="Force all variable names to be different (no reuse)",
    )

    args = parser.parse_args()

    solution_path = SOLUTION_DIR / f"task{args.task_num:03d}.py"
    if not solution_path.exists():
        print(f"ERROR: Solution file not found: {solution_path}")
        return

    code = solution_path.read_text()

    optimised = optimise_names(
        code,
        args.task_num,
        iterations=args.iterations,
        overhead=args.overhead,
        verbose=args.verbose,
        no_validate=args.no_validate,
        distinct=args.distinct,
    )

    if args.write:
        output_path = args.output or solution_path
        output_path.write_text(optimised)
        if args.verbose:
            print(f"\nWrote optimised code to: {output_path}")
    else:
        print(optimised)


if __name__ == "__main__":
    main()
