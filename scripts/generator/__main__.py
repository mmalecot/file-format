"""Makes the fixtures, and checks them with programs that are independent of this crate.

From the root of the repository, with Python 3.12 or later:

    python scripts/generator            writes the fixtures and the page that sums them up
    python scripts/generator --check    compares the fixtures with what would be written
    python scripts/generator --open     opens the fixtures with independent programs

Kinds or paths, such as `image` or `rom/game_boy_rom.gb`, limit these commands to some fixtures.
"""

import argparse
import importlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from readers import MissingProgram, Refused
from registry import FIXTURES, Fixture

GENERATOR = Path(__file__).resolve().parent
ROOT = GENERATOR.parents[1] / "fixtures"

PAGE = """# Fixtures

Complete and minimal files, made by the [generator](../scripts/generator) from the specifications of
their formats. Nothing in them is copied from existing files.

{opened} of the {count} fixtures are opened by a program that is independent of this crate.

## Unconfirmed

These fixtures follow the public documentation of their formats, but no free program confirms it.

{unconfirmed}

## Incomplete

The formats of these fixtures are closed, or need a protected content. This is what they lack:

{incomplete}
"""


def write(fixture: Fixture, tools: bool) -> str | None:
    """Writes a fixture and describes the change, if any."""
    path = ROOT / fixture.path
    if fixture.tool and path.exists() and not tools:
        return None
    content = fixture.make()
    if path.exists() and path.read_bytes() == content:
        return None
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content)
    return f"{len(content)} bytes written"


def check(fixture: Fixture) -> str | None:
    """Compares a fixture with what would be written and describes the difference, if any."""
    path = ROOT / fixture.path
    if not path.exists():
        return "missing"
    if fixture.tool or path.read_bytes() == fixture.make():
        return None
    return "different from what the generator makes"


def open_(fixture: Fixture) -> str | None:
    """Opens a fixture with an independent program and describes the refusal, if any."""
    if fixture.opens is None:
        return None
    try:
        fixture.opens(ROOT / fixture.path)
    except Refused as error:
        return f"refused: {error}"
    except MissingProgram as error:
        return f"not checked, {error} is not installed"
    return None


def page() -> str:
    """Returns the page that says how far the fixtures can be trusted."""
    fixtures = [fixture for _, fixture in sorted(FIXTURES.items())]

    def reasons(name: str) -> str:
        values = [(fixture.path, getattr(fixture, name)) for fixture in fixtures]
        return "\n".join(f"- `{path}`: {reason}" for path, reason in values if reason)

    return PAGE.format(
        opened=sum(fixture.opens is not None for fixture in fixtures),
        count=len(fixtures),
        unconfirmed=reasons("unconfirmed"),
        incomplete=reasons("incomplete"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*", help="kinds or paths of the fixtures")
    parser.add_argument("--tools", action="store_true", help="remake what a program encodes too")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare instead of writing")
    mode.add_argument("--open", action="store_true", help="open instead of writing")
    arguments = parser.parse_args()

    for module in sorted(GENERATOR.glob("*.py")):
        if module.stem != "__main__":
            importlib.import_module(module.stem)

    def selected(path: str) -> bool:
        return not arguments.paths or any(
            path == wanted or path.startswith(f"{wanted}/") for wanted in arguments.paths
        )

    fixtures = [fixture for path, fixture in sorted(FIXTURES.items()) if selected(path)]
    if arguments.open:
        with ThreadPoolExecutor(4) as executor:
            messages = list(executor.map(open_, fixtures))
    elif arguments.check:
        messages = [check(fixture) for fixture in fixtures]
    else:
        messages = [write(fixture, arguments.tools) for fixture in fixtures]

    lines = [
        f"{f.path}: {message}" for f, message in zip(fixtures, messages, strict=True) if message
    ]
    if arguments.check:
        unknown = {str(path.relative_to(ROOT)) for path in ROOT.glob("*/*")} - FIXTURES.keys()
        lines += [f"{path}: unknown to the generator" for path in sorted(unknown) if selected(path)]
    if not arguments.paths and not arguments.open:
        readme = ROOT / "README.md"
        if not readme.exists() or readme.read_text() != page():
            lines.append(f"{readme.name}: {'out of date' if arguments.check else 'written'}")
        if not arguments.check:
            readme.write_text(page())
    failed = bool(lines) and (arguments.check or arguments.open)
    print(*lines, f"{len(fixtures)} fixtures", sep="\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
