import subprocess
import sys

import pytest
import tum_esm_utils

PROJECT_DIR = tum_esm_utils.files.get_parent_dir_path(__file__, current_depth=3)


@pytest.mark.order(1)
@pytest.mark.ci
def test_static_types() -> None:
    """Type-check the Core, CLI, and tests without reading the mypy cache."""
    for path in [
        "run_pyra_core.py",
        "packages/cli/main.py",
        "tests/",
    ]:
        subprocess.run(
            [sys.executable, "-m", "mypy", "--no-incremental", path],
            cwd=PROJECT_DIR,
            check=True,
        )


@pytest.mark.order(1)
@pytest.mark.ci
def test_with_pyright() -> None:
    """Run Pyright with the repository's configuration and require it to pass."""
    subprocess.run([sys.executable, "-m", "pyright"], cwd=PROJECT_DIR, check=True)
