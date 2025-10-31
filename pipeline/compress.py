from abc import ABC, abstractmethod
from enum import Enum
import re
import warnings
import zlib

import deflate
import zopfli.zlib

from .base import Transformer


class Algorithm(ABC):
    @abstractmethod
    def __call__(self, code_bytes: bytes) -> bytes: ...


class Deflate(Algorithm):
    def __init__(self, *, level: int):
        self.level = level

    def __call__(self, code_bytes: bytes) -> bytes:
        return bytes(deflate.zlib_compress(code_bytes, compresslevel=self.level))


class Zlib(Algorithm):
    def __init__(self, *, level: int):
        self.level = level

    def __call__(self, code_bytes: bytes) -> bytes:
        return zlib.compress(code_bytes, level=self.level)


class Zopfli(Algorithm):
    def __init__(
        self, *, numiterations: int, blocksplittinglast: bool, blocksplittingmax: int
    ):
        self.numiterations = numiterations
        self.blocksplittinglast = blocksplittinglast
        self.blocksplittingmax = blocksplittingmax

    def __call__(self, code_bytes: bytes) -> bytes:
        return zopfli.zlib.compress(
            code_bytes,
            numiterations=self.numiterations,
            blocksplittinglast=self.blocksplittinglast,
            blocksplittingmax=self.blocksplittingmax,
        )


class Quote(Enum):
    SINGLE = "'"
    DOUBLE = '"'
    SINGLE_THREE = "'''"
    DOUBLE_THREE = '"""'


class Compress(Transformer):
    def __init__(
        self,
        *,
        algorithm: Algorithm,
        min_size_threshold: int,
    ):
        self.algorithm = algorithm
        self.min_size_threshold = min_size_threshold

    def escape(self, compressed: bytes, quote: Quote) -> bytes:
        raw_bytes = bytearray()
        for i in range(len(compressed)):
            b = compressed[i : i + 1]

            if b == b"\\":
                if i + 1 < len(compressed):
                    c = compressed[i + 1 : i + 2]
                    seq = b"\\" + c
                    if (
                        c in b"\x00\rNUux"
                        or (quote == Quote.SINGLE or quote == Quote.DOUBLE)
                        and c == b"\n"
                    ):
                        raw_bytes += rb"\\"
                    else:
                        try:
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore", DeprecationWarning)
                                decoded = seq.decode("unicode_escape")
                            if len(decoded) == 1:
                                raw_bytes += rb"\\"
                            else:
                                raw_bytes += b"\\"
                        except UnicodeDecodeError:
                            raw_bytes += b"\\"
                else:
                    raw_bytes += rb"\\"
            else:
                raw_bytes += b

        raw_bytes = raw_bytes.replace(b"\x00", rb"\x00").replace(b"\r", rb"\r")

        if quote == Quote.SINGLE_THREE:
            raw_bytes = raw_bytes.replace(b"'''", rb"''\'")
        elif quote == Quote.DOUBLE_THREE:
            raw_bytes = raw_bytes.replace(b'"""', rb'""\"')
        else:
            raw_bytes = raw_bytes.replace(
                quote.value.encode(), b"\\" + quote.value.encode()
            )
            raw_bytes = raw_bytes.replace(b"\n", rb"\n")

        return bytes(raw_bytes)

    def transform(self, code: str, task_num: int) -> str:
        code_bytes = code.encode()
        code_bytes = re.sub(
            b"^\t+",
            lambda m: b" " * len(m.group(0)),
            code_bytes,
            flags=re.MULTILINE,
        )

        if len(code_bytes) < self.min_size_threshold:
            return code

        compressed = self.algorithm(code_bytes)

        quotes_to_try = [
            Quote.SINGLE,
            Quote.DOUBLE,
            Quote.SINGLE_THREE,
            Quote.DOUBLE_THREE,
        ]

        results: list[str] = []
        for quote in quotes_to_try:
            raw_bytes = self.escape(compressed, quote)
            literal = quote.value.encode() + raw_bytes + quote.value.encode()

            compressed_code = (
                b"#coding:L1\nimport zlib\nexec(zlib.decompress(bytes("
                + literal
                + b",'L1')))"
            )

            results.append(compressed_code.decode("latin-1"))

        return min(results, key=len)
