"""Programs that are independent of this crate, used to check that the fixtures are valid."""

import os
import shutil
import signal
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
    process = subprocess.Popen(
        arguments,
        cwd=directory,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    try:
        output, errors = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # The program may have started others, which would outlive it
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise Refused(f"{arguments[0]} did not end within {timeout} seconds") from None
    return subprocess.CompletedProcess(arguments, process.returncode, output, errors)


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


def exported(*arguments: str, output: str, text: str) -> Reader:
    """Returns a reader that runs a program and looks for a text in the file that it writes.

    `{}` stands for the path of the fixture and `{directory}` for the directory of the file, whose
    name is `output`, where `{stem}` stands for the name of the fixture without its extension.
    """

    def read(path: Path) -> None:
        with tempfile.TemporaryDirectory() as directory:
            values = [value.replace("{directory}", directory) for value in arguments]
            process = run([value.replace("{}", str(path)) for value in values], directory)
            result = Path(directory, output.replace("{stem}", path.stem))
            if not result.exists() or text not in result.read_text():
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


def bun(code: str, output: str) -> Reader:
    """Returns a reader that runs JavaScript, `path` being the fixture, and fetches its packages."""
    code = f"const path = process.argv.at(-1);\n{code}"
    return command("bun", "-e", code, "{}", output=output, quiet=True)


def emulator(core: str, address: int = 0) -> Reader:
    """Returns a reader that runs a program and looks for the 42 that it writes at an address.

    `core` is an emulator that libretro distributes for RetroArch.
    """
    return python(
        f"""
import io, os, shutil, urllib.request, zipfile
from libretro import Session
site = "https://buildbot.libretro.com/nightly/linux/x86_64/latest"
archive = urllib.request.urlopen(f"{{site}}/{core}_libretro.so.zip").read()
library = zipfile.ZipFile(io.BytesIO(archive)).extract("{core}_libretro.so")
# MS-DOS needs a name of at most eight characters
program = shutil.copy(path, os.path.abspath("fixture" + os.path.splitext(path)[1]))
with Session(library, program) as session:
    for frame in range(300):
        session.run()
    memory = session.core.get_memory(2)  # That of the console
    print("memory:", memory[{address}])
""",
        "libretro.py",
        output="memory: 42\n",
    )


def every(*readers: Reader) -> Reader:
    """Returns a reader that needs the agreement of several ones."""

    def read(path: Path) -> None:
        for reader in readers:
            reader(path)

    return read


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
