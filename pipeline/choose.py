from .base import Transformer


class Choose(Transformer):
    def __init__(self, *transformers: Transformer):
        self.transformers = transformers

    def transform(self, code: str, task_num: int) -> str:
        results = [t.transform(code, task_num) for t in self.transformers]
        return min(results, key=len)
