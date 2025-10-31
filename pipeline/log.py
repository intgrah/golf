from .base import Transformer


class Log(Transformer):
    def transform(self, code: str) -> str:
        print(len(code))
        print(code)
        return code
