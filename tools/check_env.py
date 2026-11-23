"""Environment check: what works on this machine right now?

    python tools/check_env.py

Exit status is 0 when the offline demo can run, 1 when it cannot.
"""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

OK = "OK  "
WARN = "WARN"
FAIL = "FAIL"


def line(status: str, name: str, detail: str = "") -> None:
    print(f"[{status}] {name:<22} {detail}")


def main() -> int:
    fatal = False
    line(OK, "python", f"{platform.python_version()} ({platform.system()} {platform.release()})")

    for module, required in (("PIL", True), ("numpy", True), ("cv2", False), ("serial", False)):
        try:
            imported = __import__(module)
            version = getattr(imported, "__version__", "")
            line(OK, module, str(version))
        except Exception:
            if required:
                fatal = True
                line(FAIL, module, "missing - pip install -r requirements.txt")
            else:
                line(WARN, module, "missing - live mode unavailable, demo still runs")

    try:
        from facegate import protocol

        frame = protocol.encode("SHOW", "1", 0)
        assert protocol.decode(frame)[0] == "SHOW"
        line(OK, "protocol", frame.decode().strip())
    except Exception as exc:  # pragma: no cover
        fatal = True
        line(FAIL, "protocol", repr(exc))

    try:
        from facegate.vision.detector import build_detector

        detector = build_detector()
        line(OK, "detector", detector.name)
    except Exception as exc:  # pragma: no cover
        line(WARN, "detector", repr(exc))

    try:
        from facegate.transport import available_ports

        ports = available_ports()
        line(OK if ports else WARN, "serial ports", ", ".join(ports) or "none - use --transport mock")
    except Exception:
        line(WARN, "serial ports", "pyserial missing")

    free = shutil.disk_usage(".").free / (1024**3)
    line(OK if free > 1 else WARN, "disk", f"{free:.1f} GB free")

    print()
    if fatal:
        print("Offline demo cannot run until the FAIL lines are fixed.")
        return 1
    print("Offline demo can run: python -m facegate demo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
