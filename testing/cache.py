import hashlib
from pathlib import Path

from config.paths import CACHE_FILE


class Cache:
    def __init__(self):
        self.entries = set()
        if CACHE_FILE.exists():
            self.entries = set(CACHE_FILE.read_text().splitlines())

    def save(self) -> None:
        CACHE_FILE.parent.mkdir(exist_ok=True)
        CACHE_FILE.write_text("\n".join(sorted(self.entries)) + "\n")

    def has(self, task_num: int, solution_hash: str) -> bool:
        entry = f"{task_num:03d}:{solution_hash}"
        return entry in self.entries

    def add(self, task_num: int, solution_hash: str) -> None:
        entry = f"{task_num:03d}:{solution_hash}"
        self.entries.add(entry)

    @staticmethod
    def compute_hash(file_path: Path) -> str:
        return hashlib.sha256(file_path.read_bytes()).hexdigest()
