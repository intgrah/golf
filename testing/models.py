import copy
from dataclasses import dataclass
import importlib.util
import json
import re
from typing import Callable, Literal
from pathlib import Path
import warnings

import numpy


Matrix = list[list[int]]
Solution = Callable[[Matrix], Matrix]

_solution_cache: dict[tuple[int, Path], Solution] = {}


@dataclass
class TestCaseResult:
    task_num: int
    task_group: Literal["train"] | Literal["test"] | Literal["arc-gen"]
    passed: bool
    error: Exception | None
    got_matrix: Matrix


@dataclass
class TestCase:
    task_num: int
    task_group: Literal["train"] | Literal["test"] | Literal["arc-gen"]
    solution_dir: Path
    input: Matrix
    output: Matrix

    def verify(self) -> TestCaseResult:
        got_matrix: Matrix = []
        try:
            solution = self.get_cached_solution()
            got_matrix = solution(copy.deepcopy(self.input))

            result_json = json.dumps(got_matrix)
            result_json = result_json.replace("true", "1").replace("false", "0")
            if re.search(r"[^0-9,\[\]\s\.]", result_json):
                passed = False
            else:
                result = json.loads(result_json)
                try:
                    user_output = numpy.array(result)
                    label_output = numpy.array(self.output)
                    passed = numpy.array_equal(user_output, label_output)
                except ValueError:
                    return TestCaseResult(
                        self.task_num, self.task_group, False, None, got_matrix
                    )
            return TestCaseResult(
                self.task_num, self.task_group, passed, None, got_matrix
            )
        except AssertionError as e:
            raise e
        except Exception as e:
            return TestCaseResult(self.task_num, self.task_group, False, e, got_matrix)

    def get_cached_solution(self):
        cache_key = (self.task_num, self.solution_dir)
        if cache_key not in _solution_cache:
            _solution_cache[cache_key] = self.load_solution()
        return _solution_cache[cache_key]

    def load_solution(self) -> Solution:
        solution_filename = f"task{self.task_num:03d}.py"
        solution_path = self.solution_dir / solution_filename

        if not solution_path.exists():
            raise FileNotFoundError(f"Cannot find {solution_path}")

        spec = importlib.util.spec_from_file_location("solution", solution_path)

        if spec is None:
            raise ImportError(f"Unable to import {solution_path}")

        if spec.loader is None:
            raise ImportError(f"No loader for {solution_path}")

        module = importlib.util.module_from_spec(spec)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            spec.loader.exec_module(module)

        p: Solution = getattr(module, "p")

        if not callable(p):
            raise TypeError(f"p in {solution_path} is not callable")

        def suppress_warnings_wrapper(matrix):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                return p(matrix)

        return suppress_warnings_wrapper


@dataclass
class TaskResult:
    cached: bool
    arc_agi_correct: int
    arc_agi_total: int
    arc_gen_correct: int
    arc_gen_total: int

    @property
    def passed(self) -> bool:
        return (
            self.arc_agi_correct == self.arc_agi_total
            and self.arc_gen_correct == self.arc_gen_total
        )
