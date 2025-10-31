from abc import ABC, abstractmethod


class Transformer(ABC):
    @abstractmethod
    def transform(self, code: str, task_num: int) -> str: ...
