import tomllib
from importlib.metadata import version
from pathlib import Path

import gfbench

DIST_NAME = "gfbench"
ROOT = Path(__file__).resolve().parents[1]


def test_version_has_a_single_source_of_truth() -> None:
    with (ROOT / "pyproject.toml").open("rb") as project_file:
        project = tomllib.load(project_file)

    project_version = project["project"]["version"]
    assert isinstance(project_version, str)
    assert project_version == "0.1.3"
    assert version(DIST_NAME) == project_version
    assert gfbench.__version__ == version(DIST_NAME)
    assert 'version("gfbench")' in (ROOT / "src/gfbench/__init__.py").read_text(
        encoding="utf-8"
    )
