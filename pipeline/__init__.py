from .choose import Choose
from .compose import Compose
from .compress import Compress, Deflate, Zlib, Zopfli
from .identity import Identity
from .strip import Strip

deflate = Choose(
    *[
        Compress(
            algorithm=Deflate(level=level),
            min_size_threshold=200,
        )
        for level in range(1, 13)
    ]
)

zlib = Choose(
    *[
        Compress(
            algorithm=Zlib(level=level),
            min_size_threshold=200,
        )
        for level in range(1, 10)
    ]
)

cooked = [
    *range(1, 50),
    *range(50, 300, 50),
    *range(300, 500, 100),
    *range(500, 1000, 250),
    # *range(1000, 2000, 500),
    # *range(2000, 5000, 1000),
    # *range(5000, 25001, 5000),
]

not_cooked = [*range(1, 15)]

zopfli = Choose(
    *[
        Compress(
            algorithm=Zopfli(
                numiterations=numiterations,
                blocksplittinglast=True,
                blocksplittingmax=0,
            ),
            min_size_threshold=220,
        )
        for numiterations in cooked
    ],
)

pipeline = Compose(
    Strip(),
    Choose(Identity(), deflate, zlib, zopfli),
)
