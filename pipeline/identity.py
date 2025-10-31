from .base import Transformer


class Identity(Transformer):
    def transform(self, code: str, task_num: int) -> str:
        return code
