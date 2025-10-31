import hashlib
import re

for i in range(1, 401):
    task_file = f"solutions/task{i:03d}.py"

    try:
        with open(task_file) as f:
            sol = f.read()
        sol = re.sub(r"[a-zA-Z0-9_]", "?", sol)
        hash_value = hashlib.sha256(sol.encode()).hexdigest()
        print(hash_value)
    except FileNotFoundError:
        print()
