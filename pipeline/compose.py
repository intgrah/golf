from .base import Transformer


class Compose(Transformer):
    def __init__(self, *transformers: Transformer):
        self.transformers = transformers

    def transform(self, code: str, task_num: int) -> str:
        result = code
        for t in self.transformers:
            result = t.transform(result, task_num)
        return result
