import contextlib
import os

import filelock
import tum_esm_utils

from packages.core import main

_run_pyra_core_lock = filelock.FileLock(
    os.path.join(
        tum_esm_utils.files.get_parent_dir_path(__file__, current_depth=2),
        "run_pyra_core.lock",
    ),
    timeout=0.5,
)

if __name__ == "__main__":
    try:
        _run_pyra_core_lock.acquire()
        try:
            # The status check can fall back to process discovery if this write fails.
            pid_path = os.path.splitext(os.path.abspath(__file__))[0] + ".pid"
            with contextlib.suppress(OSError), open(pid_path, "w", encoding="ascii") as f:
                f.write(str(os.getpid()))
            main.run()
        finally:
            _run_pyra_core_lock.release()
    except filelock.Timeout:
        print("Aborting start: core process is already running")
