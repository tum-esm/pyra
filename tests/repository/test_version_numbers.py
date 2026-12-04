import os
import re
import subprocess
import sys

import pytest
import tum_esm_utils
from packaging.version import Version

from packages.core.types.config import GeneralConfig, PartialGeneralConfig
from tests.fixtures import SAMPLE_CONFIG

PROJECT_DIR = tum_esm_utils.files.get_parent_dir_path(__file__, current_depth=3)


@pytest.mark.order(2)
@pytest.mark.ci
def test_version_numbers() -> None:
    """Keep every project version declaration in sync with pyproject.toml."""
    # pyproject.toml defines the release version used by all checks below.
    version = tum_esm_utils.files.load_toml_file(os.path.join(PROJECT_DIR, "pyproject.toml"))[
        "project"
    ]["version"]
    # Keep the existing alpha/beta conversion used by the installer filenames.
    installer_version = version.replace("alpha.", "").replace("beta.", "")

    for path, keys, expected in (
        # Starter config: the version copied into new installations.
        ("config/config.default.json", ("general", "version"), version),
        # UI package: the version exposed to the frontend by Vite.
        ("packages/ui/package.json", ("version",), version),
        # Tauri config: the version bundled into the desktop installers.
        ("packages/ui/src-tauri/tauri.conf.json", ("version",), installer_version),
        # Generated UI schema: the version accepted when validating config JSON.
        (
            "packages/ui/src/config.schema.json",
            ("$defs", "GeneralConfig", "properties", "version", "const"),
            version,
        ),
    ):
        value = tum_esm_utils.files.load_json_file(os.path.join(PROJECT_DIR, path))
        for key in keys:
            value = value[key]
        assert value == expected, f"Update {path}: expected version {expected}, got {value}"

    # Cargo manifest: the desktop application's Rust package version.
    cargo = tum_esm_utils.files.load_toml_file(
        os.path.join(PROJECT_DIR, "packages/ui/src-tauri/Cargo.toml")
    )
    assert cargo["package"]["version"] == installer_version, "Update Cargo.toml"

    for path, package_name, expected in (
        # Python lockfile: the local project entry uses Python version normalization.
        ("uv.lock", "pyra", str(Version(version))),
        # Rust lockfile: check the application entry, leaving dependency versions alone.
        ("packages/ui/src-tauri/Cargo.lock", "pyra-ui", installer_version),
    ):
        lock = tum_esm_utils.files.load_toml_file(os.path.join(PROJECT_DIR, path))
        package = next(p for p in lock["package"] if p["name"] == package_name)
        assert package["version"] == expected, f"Update {path}: expected version {expected}"

    # Python config models: both full configs and partial updates constrain the version.
    for model in (GeneralConfig, PartialGeneralConfig):
        field = model.model_json_schema()["properties"]["version"]
        assert field["const"] == version, f"Update {model.__name__}.version Literal"
    # Partial config: its default must match even when an update omits the version.
    assert PartialGeneralConfig.model_fields["version"].default == version, (
        "Update PartialGeneralConfig.version default"
    )
    # Test fixture: the shared sample config must represent the current release.
    assert SAMPLE_CONFIG.general.version == version, "Update tests/fixtures.py"

    # UI TypeScript types: config version literals must match the backend models.
    with open(os.path.join(PROJECT_DIR, "packages/ui/src/custom-types.ts"), encoding="utf-8") as f:
        versions = re.findall(r"\bversion\s*:\s*['\"]([^'\"]+)['\"]", f.read())
    assert versions and all(v == version for v in versions), (
        "Update custom-types.ts version literals"
    )

    for path in (
        # Environment template: the example points to the current installation directory.
        "packages/ui/.env.example",
        # Setup guide: include a directory example for the current release.
        "docs/src/content/docs/user-guide/setup.mdx",
    ):
        with open(os.path.join(PROJECT_DIR, path), encoding="utf-8") as f:
            assert f"pyra-{version}" in f.read(), f"Update the current version example in {path}"

    # CLI entry point: verify the version users see when running the info command.
    cli_info_stdout = subprocess.check_output(
        [sys.executable, "packages/cli/main.py", "info"], cwd=PROJECT_DIR, text=True
    ).strip()
    assert cli_info_stdout == (
        f'This CLI is running PYRA version {version} in directory "{PROJECT_DIR}"'
    ), "Update packages/cli/main.py version"
