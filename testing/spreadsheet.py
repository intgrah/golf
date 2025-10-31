from collections import Counter
import csv
from dataclasses import dataclass

from config.paths import SPREADSHEET_FILE


@dataclass
class TaskData:
    scores: list[tuple[int, int]]
    all_scores: list[int]  # All scores for beaten count calculation
    jailctf: int | None
    fouratj: int | None
    jkmwi: int | None
    num_solutions: int


def get_spreadsheet() -> dict[int, TaskData]:
    with open(SPREADSHEET_FILE, "r") as f:
        reader = csv.reader(f)
        rows: list[list[str]] = list(reader)

    task_data = {}

    for row in rows[11:]:
        task_num = int(row[0])
        scores = [
            int(score)
            for i, score in enumerate(row[1:])
            if score.isdigit() and i != 11  # Do not include our own scores
        ]

        # The team jailctf merger
        jailctf_index = 5
        jailctf_score = None
        if len(row) > jailctf_index and row[jailctf_index].isdigit():
            jailctf_score = int(row[jailctf_index])

        # The team 4atj/sisyphus/luke/seek
        fouratj_index = 1
        fouratj_score = None
        if len(row) > fouratj_index and row[fouratj_index].isdigit():
            fouratj_score = int(row[fouratj_index])

        # The team Joking/MeWhenI
        jmwi_index = 3
        jmwi_score = None
        if len(row) > jmwi_index and row[jmwi_index].isdigit():
            jmwi_score = int(row[jmwi_index])

        if scores:
            sorted_scores = sorted(Counter(scores).items())
            task_data[task_num] = TaskData(
                scores=sorted_scores[:3],
                all_scores=scores,
                jailctf=jailctf_score,
                fouratj=fouratj_score,
                jkmwi=jmwi_score,
                num_solutions=len(scores),
            )

    return task_data
