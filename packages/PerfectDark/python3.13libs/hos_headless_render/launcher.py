from uuid import uuid4
from pathlib import Path
import subprocess
import hou
from .job import write_json
from .validation import validate


def executable():
    path = Path(hou.getenv("HFS")) / "bin" / "hython.exe"
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def prepare(job):
    validate(job)
    directory = Path(job["hip"]).parent / ".hos_render" / (job["action"] + "_" + uuid4().hex)
    directory.mkdir(parents=True)
    file = directory / "job.json"
    args = [str(executable()), "-u", str(Path(__file__).with_name("worker.py")), str(file)]
    write_json(file, job)
    return directory, args


def command(job):
    _, args = prepare(job)
    return "& " + " ".join("'" + a.replace("'", "''") + "'" for a in args)


def launch(job):
    directory, args = prepare(job)
    visible = job["action"] == "render" and job["console"]
    flags = subprocess.CREATE_NEW_CONSOLE if visible else subprocess.CREATE_NO_WINDOW
    # No pipes owned by the GUI. Capture native startup failures even before Python runs.
    capture = not visible or job["log"]
    with (directory / "startup.log").open("wb") as stream:
        process = subprocess.Popen(args, creationflags=flags, close_fds=True,
                                   stdin=subprocess.DEVNULL,
                                   stdout=stream if capture else None,
                                   stderr=subprocess.STDOUT if capture else None)
    return process, directory
