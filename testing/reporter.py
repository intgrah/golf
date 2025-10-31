import re
from datetime import datetime

from lib.style import Bold, Dim, Fg, Italic, Underline


def print_results(
    complete_results: list[
        tuple[int, tuple[tuple[int, int], tuple[int, int]] | None, int]
    ],
    git_timestamps: dict[int, int],
    competition_data: dict,
    hide_scores: bool = False,
    percent_deltas: dict[int, float] = None,
) -> None:
    def print_row(*cols: str) -> None:
        widths = [1, 10, 5, 8, 7, 6, 6, 6, 7, 7, 7, 7, 6, 6, 6, 4, 15]

        for col, width in zip(cols, widths):
            # Remove ANSI escape sequences
            visible_width = len(re.sub(r"\x1b\[[0-9;]*m", "", col))
            padding = width - visible_width
            print(f"{col}{' ' * padding}", end=" ")

        print()

    # Header
    print(f"{Bold.ON}{Underline.ON}", end="")
    print_row(
        "",
        "Task",
        "AGI",
        "GEN",
        "Bytes",
        "Δ",
        "Cum Δ",
        "Δ%",
        "Gold",
        "Silver",
        "Bronze",
        "jctf",
        "4atj",
        "jkmwi",
        "Beaten",
        "Sol",
        "Modified",
    )
    print(f"{Underline.RESET}{Bold.RESET}", end="")

    cumulative_gold_delta = 0
    for task_num, result, solution_bytes in complete_results:
        solution_filename = f"task{task_num:03d}.py"

        task_correct = False
        if result:
            (arc_agi_correct, arc_agi_total), (arc_gen_correct, arc_gen_total) = result
            task_correct = (
                arc_agi_correct == arc_agi_total and arc_gen_correct == arc_gen_total
            )

        # Calculate gold delta for this task
        gold_delta = 0
        if result and task_correct and task_num in competition_data:
            task_data = competition_data[task_num]
            if task_data.scores:
                gold_bytes = task_data.scores[0][0]
                gold_delta = solution_bytes - gold_bytes
                cumulative_gold_delta += gold_delta

        # Skip gold/diamond rows if hide_scores is enabled
        if hide_scores and task_correct and task_num in competition_data:
            task_data = competition_data[task_num]
            if task_data.scores and solution_bytes <= task_data.scores[0][0]:
                continue

        timestamp_str = format_timestamp(task_num, git_timestamps)
        competition_cols = format_competition_data(
            task_num, competition_data, solution_bytes if result else None, task_correct
        )

        # Get percentage delta
        percent_delta = None
        if percent_deltas and task_num in percent_deltas:
            pct = percent_deltas[task_num]
            if pct != 100000:
                percent_delta = pct

        if result:
            print_result_row(
                print_row,
                solution_filename,
                result,
                solution_bytes,
                task_num,
                competition_data,
                task_correct,
                competition_cols,
                timestamp_str,
                gold_delta if task_correct and gold_delta != 0 else None,
                cumulative_gold_delta if task_correct else None,
                percent_delta if task_correct else None,
            )
        else:
            print_row(
                f"{Dim.ON}?{Dim.RESET}",
                f"{Dim.ON}{solution_filename}{Dim.RESET}",
                "",
                "",
                "",
                "",
                "",
                "",
                *competition_cols,
                timestamp_str,
            )

    # Summary statistics
    print()
    print_summary(print_row, complete_results, competition_data)
    save_results(complete_results, competition_data)


def format_timestamp(task_num: int, git_timestamps: dict[int, int]) -> str:
    if task_num not in git_timestamps:
        return ""

    timestamp = git_timestamps[task_num]
    now = datetime.now().timestamp()
    diff_seconds = now - timestamp
    diff_hours = diff_seconds / 3600
    diff_days = diff_hours / 24

    if diff_days < 3:
        timestamp_colour = Fg.DARK_GREY
    elif diff_days < 7:
        timestamp_colour = Fg.LIGHT_GREY
    else:
        timestamp_colour = Fg.WHITE

    if diff_days >= 1:
        return f"{timestamp_colour}({int(diff_days)} days ago){Fg.RESET if timestamp_colour else ''}"
    else:
        return f"{timestamp_colour}({int(diff_hours)} hours ago){Fg.RESET if timestamp_colour else ''}"


def format_competition_data(
    task_num: int,
    competition_data: dict,
    solution_bytes: int | None = None,
    task_correct: bool = False,
) -> tuple[str, str, str, str, str, str, str, str]:
    if task_num not in competition_data:
        return "", "", "", "", "", "", "", ""

    task_data = competition_data[task_num]
    top_three = task_data.scores
    jailctf_score = task_data.jailctf
    fouratj_score = task_data.fouratj
    jmwi_score = task_data.jkmwi
    num_solvers = task_data.num_solutions

    # Calculate beaten count - how many people in the spreadsheet have beaten our score
    beaten_count = 0
    if solution_bytes is not None and task_correct:
        beaten_count = sum(1 for score in task_data.all_scores if score < solution_bytes)

    # Format medals
    medals = []
    for i in range(3):
        if i < len(top_three):
            medals.append(f"{Dim.ON}{top_three[i][0]}({top_three[i][1]}){Dim.RESET}")
        else:
            medals.append("")
    gold, silver, bronze = medals

    def format_team_score(team_score):
        if team_score is None:
            return ""
        symbol = " "
        if solution_bytes is not None and task_correct:
            if solution_bytes < team_score:
                symbol = f"{Fg.LIGHT_GREEN}<{Fg.RESET}"
            elif solution_bytes == team_score:
                symbol = f"{Fg.WHITE}={Fg.RESET}"
            else:
                symbol = f"{Fg.LIGHT_RED}>{Fg.RESET}"
        return f"{symbol}{Italic.ON}{Fg.LIGHT_GREY}{team_score}{Fg.RESET}{Italic.RESET}"

    jailctf_str = format_team_score(jailctf_score)
    fouratj_str = format_team_score(fouratj_score)
    jmwi_str = format_team_score(jmwi_score)
    solvers_str = f"{Dim.ON}{num_solvers}{Dim.RESET}"

    # Format beaten count with color coding
    beaten_str = ""
    if solution_bytes is not None and task_correct:
        if beaten_count == 0:
            beaten_str = f"{Fg.GREEN}{beaten_count}{Fg.RESET}"
        elif beaten_count <= 2:
            beaten_str = f"{Fg.LIGHT_GREEN}{beaten_count}{Fg.RESET}"
        elif beaten_count <= 5:
            beaten_str = f"{Fg.YELLOW_GREEN}{beaten_count}{Fg.RESET}"
        elif beaten_count <= 10:
            beaten_str = f"{Fg.YELLOW}{beaten_count}{Fg.RESET}"
        elif beaten_count <= 20:
            beaten_str = f"{Fg.ORANGE}{beaten_count}{Fg.RESET}"
        elif beaten_count <= 30:
            beaten_str = f"{Fg.LIGHT_RED}{beaten_count}{Fg.RESET}"
        else:
            beaten_str = f"{Fg.RED}{beaten_count}{Fg.RESET}"

    return gold, silver, bronze, jailctf_str, fouratj_str, jmwi_str, beaten_str, solvers_str


def format_bytes_column(
    solution_bytes: int, task_num: int, competition_data: dict, task_correct: bool
) -> str:
    bytes_colour = Fg.WHITE
    bytes_str = f"{solution_bytes:3d}"

    if task_num in competition_data:
        task_data = competition_data[task_num]
        if task_correct and task_data.scores:
            top_score = task_data.scores[0][0]
            diff = solution_bytes - top_score

            if diff < 0:
                bytes_colour = Fg.TEAL
                bytes_str += " !!!"
            elif diff == 0:
                bytes_colour = Fg.GREEN
                bytes_str += " ==="
            elif diff <= 5:
                bytes_colour = Fg.LIGHT_GREEN
                bytes_str += " *"
            elif diff <= 10:
                bytes_colour = Fg.YELLOW_GREEN
                bytes_str += " ."
            elif diff <= 20:
                bytes_colour = Fg.YELLOW
            elif diff <= 30:
                bytes_colour = Fg.ORANGE
                bytes_str += " "
            elif diff <= 50:
                bytes_colour = Fg.DARK_ORANGE
                bytes_str += " ?"
            elif diff <= 75:
                bytes_colour = Fg.LIGHT_RED
                bytes_str += " ?!"
            elif diff <= 100:
                bytes_colour = Fg.RED
                bytes_str += " ??"
            else:
                bytes_colour = Fg.DARK_RED
                bytes_str += " ???"

    return f"{bytes_colour}{bytes_str}{Fg.RESET}"


def print_result_row(
    print_row,
    solution_filename: str,
    result: tuple[tuple[int, int], tuple[int, int]],
    solution_bytes: int,
    task_num: int,
    competition_data: dict,
    task_correct: bool,
    competition_cols: tuple,
    timestamp_str: str,
    gold_delta: int | None = None,
    cumulative_gold_delta: int | None = None,
    percent_delta: float | None = None,
) -> None:
    (arc_agi_correct, arc_agi_total), (arc_gen_correct, arc_gen_total) = result

    status = f"{Fg.LIGHT_GREEN}✓{Fg.RESET}" if task_correct else f"{Fg.LIGHT_RED}✘"
    arc_gen_display = f"{arc_gen_correct}/{arc_gen_total}" + (
        "" if task_correct else Fg.RESET
    )
    bytes_str = format_bytes_column(
        solution_bytes, task_num, competition_data, task_correct
    )

    delta_str = ""
    if gold_delta is not None:
        delta_str = f"{Dim.ON}{gold_delta:+d}{Dim.RESET}"

    cum_delta_str = ""
    if cumulative_gold_delta is not None:
        cum_delta_str = f"{Dim.ON}{cumulative_gold_delta:+d}{Dim.RESET}"

    percent_delta_str = ""
    if percent_delta is not None:
        # Format percentage with color
        pct_value = percent_delta * 100
        if pct_value < 0:
            # Diamond - better than gold
            color = Fg.TEAL
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value == 0:
            # Gold
            color = Fg.GREEN
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 3:
            # Very close
            color = Fg.LIGHT_GREEN
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 7:
            # Close
            color = Fg.YELLOW_GREEN
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 15:
            # Moderate
            color = Fg.YELLOW
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 25:
            # Getting worse
            color = Fg.ORANGE
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 40:
            # Bad
            color = Fg.DARK_ORANGE
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 60:
            # Very bad
            color = Fg.LIGHT_RED
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        elif pct_value <= 100:
            # Terrible
            color = Fg.RED
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"
        else:
            # Extremely bad
            color = Fg.DARK_RED
            percent_delta_str = f"{color}{pct_value:+.0f}%{Fg.RESET}"

    print_row(
        status,
        solution_filename,
        f"{arc_agi_correct}/{arc_agi_total}",
        arc_gen_display,
        bytes_str,
        delta_str,
        cum_delta_str,
        percent_delta_str,
        *competition_cols,
        timestamp_str,
    )


def print_summary(
    print_row,
    complete_results: list[
        tuple[int, tuple[tuple[int, int], tuple[int, int]] | None, int]
    ],
    competition_data: dict,
) -> None:
    """Print summary statistics."""
    total_tasks_correct = 0
    total_tasks = 0
    total_arc_agi_correct = 0
    total_arc_agi = 0
    total_arc_gen_correct = 0
    total_arc_gen = 0
    total_bytes = 0
    total_score = 0
    gold_medals = 0
    diamond_medals = 0

    for task_num, result, solution_bytes in complete_results:
        if result:
            (arc_agi_correct, arc_agi_total), (arc_gen_correct, arc_gen_total) = result
            task_correct = (
                arc_agi_correct == arc_agi_total and arc_gen_correct == arc_gen_total
            )

            total_tasks_correct += task_correct
            total_tasks += 1
            total_arc_agi_correct += arc_agi_correct
            total_arc_agi += arc_agi_total
            total_arc_gen_correct += arc_gen_correct
            total_arc_gen += arc_gen_total
            total_bytes += solution_bytes
            total_score += task_correct * max(1, 2500 - solution_bytes)

            # Count medals
            if task_correct and task_num in competition_data:
                task_data = competition_data[task_num]
                if task_data.scores:
                    top_score = task_data.scores[0][0]
                    if solution_bytes < top_score:
                        diamond_medals += 1
                    elif solution_bytes == top_score:
                        gold_medals += 1

    print(f"{Bold.ON}", end="")
    print_row(
        "",
        f"{total_tasks_correct}/{total_tasks}",
        f"{total_arc_agi_correct}/{total_arc_agi}",
        f"{total_arc_gen_correct}/{total_arc_gen}",
        str(total_bytes),
        "",
        "",
        "",
        "",
    )
    print(f"{Bold.RESET}", end="")

    if total_tasks == 0:
        return

    pass_pct = 100 * total_tasks_correct / total_tasks
    arc_agi_pct = 100 * total_arc_agi_correct / total_arc_agi if total_arc_agi else 0
    arc_gen_pct = 100 * total_arc_gen_correct / total_arc_gen if total_arc_gen else 0
    avg_bytes = total_bytes / total_tasks

    print_row(
        "",
        f"{pass_pct:.1f}%",
        f"{arc_agi_pct:.1f}%",
        f"{arc_gen_pct:.1f}%",
        f"Avg {avg_bytes:.1f}",
        "",
        "",
        "",
        "",
    )
    print_row(
        "",
        f"Score: {Bold.ON}{total_score}{Bold.RESET}",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    )
    print_row(
        "",
        f"Diamond: {diamond_medals} Gold: {gold_medals}",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    )


def save_results(
    complete_results: list[
        tuple[int, tuple[tuple[int, int], tuple[int, int]] | None, int]
    ],
    competition_data: dict,
) -> None:
    with open("out.log", "w") as f:
        for task_num, result, b in complete_results:
            task_correct = False
            if result:
                (arc_agi_correct, arc_agi_total), (arc_gen_correct, arc_gen_total) = (
                    result
                )
                task_correct = (
                    arc_agi_correct == arc_agi_total
                    and arc_gen_correct == arc_gen_total
                )

            if task_num == 305:
                b = 57
            f.write(f"{b}\n" if b and task_correct else "\n")
