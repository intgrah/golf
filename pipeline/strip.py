import re

from .base import Transformer


class Strip(Transformer):
    def transform(self, code: str, task_num: int) -> str:
        lines = []

        for line in code.split("\n"):
            line = re.sub(r"#.*$", "", line).rstrip()

            if line:
                lines.append(line)

        return "\n".join(lines)
