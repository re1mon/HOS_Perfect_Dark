import json
import os
from pathlib import Path
import tempfile
import time
from contextlib import suppress


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent,
                                         delete=False)
    try:
        with stream:
            json.dump(data, stream, indent=2)
        # Windows can refuse replacement while another process reads the status.
        for delay in (0.01, 0.025, 0.05, 0.1, 0.2):
            try:
                os.replace(stream.name, path)
                return
            except PermissionError:
                time.sleep(delay)
        os.replace(stream.name, path)
    finally:
        with suppress(OSError):
            os.unlink(stream.name)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def stamp(path):
    stat = Path(path).stat()
    return [stat.st_size, stat.st_mtime_ns]
