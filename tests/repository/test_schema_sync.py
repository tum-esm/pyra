import os
import subprocess
import sys

import pytest
import tum_esm_utils

PROJECT_DIR = tum_esm_utils.files.get_parent_dir_path(__file__, current_depth=3)
GENERATED_PATHS = (
    "packages/ui/src/config.schema.json",
    "docs/src/content/docs/user-guide/known-exceptions.mdx",
)


@pytest.mark.ci
def test_schema_and_exception_reference_are_in_sync() -> None:
    """Catch uncommitted schema or exception documentation updates by regenerating both."""
    contents_before: dict[str, str] = {}
    for path in GENERATED_PATHS:
        with open(os.path.join(PROJECT_DIR, path), encoding="utf-8") as f:
            contents_before[path] = f.read()

    subprocess.run(
        [sys.executable, os.path.join(PROJECT_DIR, "scripts", "sync_schemas.py")],
        cwd=PROJECT_DIR,
        check=True,
    )

    for path in GENERATED_PATHS:
        with open(os.path.join(PROJECT_DIR, path), encoding="utf-8") as f:
            contents_after = f.read()
        assert contents_before[path] == contents_after, (
            f"{path} was out of sync. Run python scripts/sync_schemas.py and commit the output."
        )
