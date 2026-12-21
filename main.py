"""Write the cat's one-line excuse to /output/entry.txt.

The write is atomic (temp file in the same directory, fsync, then
os.replace) and verified by reading the result back, so a crash or a
concurrent reader can never observe a half-written entry. Re-running
when the file is already correct is a no-op apart from fixing its
permissions, which keeps the program idempotent.
"""

import os
import sys
import tempfile

LINE = (
    "Your plant was hogging my 3 p.m. sunbeam, so I relocated it to the "
    "floor; management has reviewed your complaint and shredded it."
)

OUTPUT_DIR = "/output"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "entry.txt")
EXPECTED = (LINE + "\n").encode("utf-8")


def validate(line: str) -> None:
    """The entry must stay exactly one non-empty, trimmed line."""
    if not line or line != line.strip():
        raise ValueError("entry must be non-empty with no surrounding space")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")


def _fsync_dir(path: str) -> None:
    """Best-effort fsync of a directory so the rename itself is durable."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def write_entry() -> None:
    validate(LINE)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Idempotent fast path: correct bytes already on disk, just make
    # sure the permissions are readable and leave the file untouched.
    try:
        with open(OUTPUT_PATH, "rb") as handle:
            if handle.read() == EXPECTED:
                os.chmod(OUTPUT_PATH, 0o644)
                return
    except FileNotFoundError:
        pass

    fd, tmp_path = tempfile.mkstemp(dir=OUTPUT_DIR, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(EXPECTED)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, OUTPUT_PATH)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    _fsync_dir(OUTPUT_DIR)

    # Verify what actually landed on disk, byte for byte.
    with open(OUTPUT_PATH, "rb") as handle:
        if handle.read() != EXPECTED:
            raise IOError(f"{OUTPUT_PATH} does not contain the expected entry")


def main() -> int:
    write_entry()
    return 0


if __name__ == "__main__":
    sys.exit(main())
