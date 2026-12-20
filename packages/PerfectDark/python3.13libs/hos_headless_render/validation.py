from pathlib import Path
import re
from .job import stamp


def validate(job):
    hip = Path(job["hip"])
    if not hip.is_file() or hip.suffix.lower() not in (".hip", ".hiplc", ".hipnc"):
        raise ValueError("Select a saved HIP, HIPLC or HIPNC file")
    if stamp(hip) != job["stamp"]:
        raise ValueError("Scene changed on disk. Refresh before continuing.")
    if job["action"] == "inspect":
        return
    if job["action"] != "render" or not job.get("node"):
        raise ValueError("Select a compatible render node")
    frames = job.get("frames")
    if frames:
        start, end, step = frames
        if end < start or step <= 0:
            raise ValueError("Check frame order and increment")
    output = job.get("output")
    if output is not None:
        if not output.strip() or Path(output).suffix.lower() in ("", ".hip", ".hiplc", ".hipnc"):
            raise ValueError("Specify an image filename and extension")
        if not job["safe"]:
            raise ValueError("Cannot override multiple products")
        if frames and frames[1] - frames[0] >= frames[2] and not re.search(
                r"\$(?:F|T|\{F|\{T)|`", Path(output).name):
            raise ValueError("Use a frame token such as $F4 for an image sequence")
