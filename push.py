import os
import sys


def main():
    if len(sys.argv) < 2:
        print("usage: main TASK")
        sys.exit(1)

    task_num = int(sys.argv[1])
    task_name = f"task{task_num:03d}"
    sol_path = f"solutions/{task_name}.py"
    build_path = f"build/{task_name}.py"

    if not os.path.isfile(sol_path):
        print(f"Error: {sol_path} not found")
        sys.exit(1)

    # Count bytes
    with open(sol_path, "rb") as f:
        sol_bytes_count = len(f.read().strip())
    with open(build_path, "rb") as f:
        build_bytes_count = len(f.read())
    bytes_string = str(build_bytes_count)
    if build_bytes_count < sol_bytes_count:
        bytes_string += f" ({sol_bytes_count})"

    os.system(f'git add "{sol_path}"')
    os.system(f'git commit -m "{task_name}: {bytes_string} bytes"')
    os.system("git push")


if __name__ == "__main__":
    main()
