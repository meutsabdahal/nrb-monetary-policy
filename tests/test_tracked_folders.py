"""Step 0.2: the folders whose files must be tracked are never git-ignored."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# The tracked data named in AGENTS.md, and the experiment logs, tracked since
# notes/experiments/ was un-ignored on 2026-10-18.
TRACKED = (
    "data/stance_lexicon",
    "data/registry",
    "data/baselines",
    "notes/experiments",
    "docs",
)

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout"
)


def ignored(path: str) -> bool:
    """Whether the ignore rules match path, whatever the index already tracks."""
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", "--no-index", path], cwd=ROOT, check=False
    )
    if result.returncode not in (0, 1):
        pytest.skip(f"git check-ignore failed with status {result.returncode}")
    return result.returncode == 0


@pytest.mark.parametrize("folder", TRACKED)
def test_tracked_folder_is_not_git_ignored(folder: str) -> None:
    # The folder itself, a new file in it, and every file it already holds, since a
    # pattern such as notes/* or *.csv ignores files without ignoring their folder.
    paths = [f"{folder}/", f"{folder}/new_file"]
    paths += [p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*") if p.is_file()]
    assert [path for path in paths if ignored(path)] == []
