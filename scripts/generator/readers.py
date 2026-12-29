"""Programs that are independent of this crate, used to check that the fixtures are valid."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from registry import Reader


class MissingProgram(Exception):
    """The program that opens a fixture is not installed."""


class Refused(Exception):
    """A fixture was refused by the program that should open it."""


def run(arguments: list[str], directory: str, timeout: int = 180) -> subprocess.CompletedProcess:
    """Runs a program in a directory and returns its outcome."""
    if shutil.which(arguments[0]) is None:
        raise MissingProgram(arguments[0])
    return subprocess.run(
        arguments,
        cwd=directory,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
    )


def command(*arguments: str, output: str = "", quiet: bool = False) -> Reader:
    """Returns a reader that runs a program, `{}` standing for the path of the fixture.

    The program must succeed and print `output`. When `quiet` is set, it must not complain on its
    error stream either.
    """

    def read(path: Path) -> None:
        with tempfile.TemporaryDirectory() as directory:
            process = run([argument.replace("{}", str(path)) for argument in arguments], directory)
        if process.returncode != 0 or output not in process.stdout + process.stderr:
            raise Refused((process.stderr.strip() or process.stdout.strip())[-300:])
        if quiet and process.stderr.strip():
            raise Refused(process.stderr.strip()[-300:])

    return read


def python(code: str, *packages: str, output: str = "") -> Reader:
    """Returns a reader that runs Python code with packages, `path` being the fixture."""
    options = [option for package in packages for option in ("--with", package)]
    code = f"import sys; path = sys.argv[1]\n{code}"
    return command(
        *("uv", "run", "--quiet", "--no-project", *options, "python", "-c", code, "{}"),
        output=output,
    )


def libreoffice(text: str, extension: str = "txt") -> Reader:
    """Returns a reader that converts a document with LibreOffice and looks for its text.

    `extension` is the format of the conversion: `txt`, `csv`, or `pdf` for what has no text export.
    """

    def read(path: Path) -> None:
        with tempfile.TemporaryDirectory() as directory:
            profile = f"-env:UserInstallation=file://{directory}/profile"
            options = ["--headless", "--convert-to", extension, "--outdir", directory]
            process = run(["soffice", profile, *options, str(path)], directory)
            converted = Path(directory, f"{path.stem}.{extension}")
            if not converted.exists():
                raise Refused(process.stderr.strip()[-300:])
            if extension == "pdf":
                content = run(["pdftotext", str(converted), "-"], directory).stdout
            else:
                content = converted.read_text(errors="replace")
        if text not in content:
            raise Refused(f"{text!r} is missing from {content[:100]!r}")

    return read


# Decodes every stream of an audio or video file.
ffmpeg = command(
    *("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", "{}", "-map", "0", "-f", "null", "-"),
    quiet=True,
)

# Decodes an image.
magick = command("magick", "{}", "null:", quiet=True)

# Checks the well-formedness of an XML document.
xmllint = command("xmllint", "--noout", "--nonet", "{}", quiet=True)


def seven_zip(name: str) -> Reader:
    """Returns a reader that tests an archive or a disk image and looks for an entry."""

    def read(path: Path) -> None:
        command("7z", "t", "-p", "{}")(path)
        command("7z", "l", "-p", "{}", output=name)(path)

    return read
