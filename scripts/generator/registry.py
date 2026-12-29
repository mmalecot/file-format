"""Registry of the fixtures, filled by one module per kind of file format."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

type Maker = Callable[[], bytes]
type Reader = Callable[[Path], None]


@dataclass(frozen=True)
class Fixture:
    """A fixture, the function that makes it and how far it can be trusted."""

    path: str
    make: Maker
    opens: Reader | None
    unconfirmed: str | None
    incomplete: str | None
    tool: str | None


FIXTURES: dict[str, Fixture] = {}


def fixture(
    path: str,
    *,
    opens: Reader | None = None,
    unconfirmed: str | None = None,
    incomplete: str | None = None,
    tool: str | None = None,
) -> Callable[[Maker], Maker]:
    """Registers the function that makes the fixture at a path relative to `fixtures`.

    The tests read the expected format in this path: its directory is the kind of the format and
    its name the one of the format in snake case, with a number when there are several fixtures.

    Exactly one of these arguments says how far the fixture can be trusted:

    - `opens`: the independent program that opens it
    - `unconfirmed`: why no free program can confirm it, although it follows its documentation
    - `incomplete`: what it lacks, because the format is closed or needs a protected content

    `tool` names the program that encodes the fixture when its format is too complex to be written
    by hand. Its output depends on the version of the program, so it is not remade by default.
    """
    if sum(argument is not None for argument in (opens, unconfirmed, incomplete)) != 1:
        raise ValueError(f"{path} needs exactly one of opens, unconfirmed and incomplete")

    def register(make: Maker) -> Maker:
        if path in FIXTURES:
            raise ValueError(f"{path} is registered twice")
        FIXTURES[path] = Fixture(path, make, opens, unconfirmed, incomplete, tool)
        return make

    return register
