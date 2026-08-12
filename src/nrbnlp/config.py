"""Module 1: Configuration loading.

Loads config/config.yaml once, resolves all relative paths against the project
root, and exposes a dotted-access object so downstream modules never hard-code
a path, model id, or threshold.

Secrets do not live here: `load_config` also reads a gitignored `.env` at the
project root into the environment (HF_TOKEN for the gated IndicTrans2 repo).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


ROOT_ENV_VAR = "NRBNLP_ROOT"
_ROOT_MARKER = Path("config") / "config.yaml"


def _is_root(candidate: Path) -> bool:
    return (candidate / _ROOT_MARKER).is_file()


def project_root() -> Path:
    """Return the repository root.

    Resolution order, so the package works from a source checkout, an editable
    install, a site-packages install, and any working directory:
      1. the NRBNLP_ROOT environment variable, if set;
      2. the nearest ancestor of this file holding config/config.yaml;
      3. the nearest ancestor of the current working directory holding it.
    """
    env = os.environ.get(ROOT_ENV_VAR)
    if env:
        root = Path(env).expanduser().resolve()
        if not _is_root(root):
            raise FileNotFoundError(
                f"{ROOT_ENV_VAR}={root} does not contain {_ROOT_MARKER}"
            )
        return root

    here = Path(__file__).resolve()
    for candidate in here.parents:
        if _is_root(candidate):
            return candidate

    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if _is_root(candidate):
            return candidate

    raise FileNotFoundError(
        f"Could not locate the project root: no {_ROOT_MARKER} above {here} "
        f"or {cwd}. Set {ROOT_ENV_VAR} to the repository root."
    )


def load_dotenv(root: Path | None = None) -> None:
    """Populate os.environ from the project-root `.env`, without overriding.

    Credentials stay out of config.yaml (which is in git) and out of the code.
    HF_TOKEN lives here because the IndicTrans2 checkpoint is a gated Hugging
    Face repo. Variables already set in the real environment always win, so
    Colab or CI can export them directly and ignore the file.
    """
    path = (root if root is not None else project_root()) / ".env"
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip().removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


class Config:
    """Thin dotted-access wrapper around the parsed YAML."""

    def __init__(self, data: dict[str, Any], root: Path):
        self._data = data
        self._root = root

    def __getattr__(self, name: str) -> Any:
        try:
            value = self._data[name]
        except KeyError as exc:  # pragma: no cover - defensive
            raise AttributeError(name) from exc
        if isinstance(value, dict):
            return Config(value, self._root)
        return value

    def __getitem__(self, name: str) -> Any:
        return self.__getattr__(name)

    def get(self, name: str, default: Any = None) -> Any:
        return self._data.get(name, default)

    def as_dict(self) -> dict[str, Any]:
        return self._data

    @property
    def root(self) -> Path:
        """The project root every relative path is resolved against."""
        return self._root

    def resolve(self, rel: str | os.PathLike) -> Path:
        """Resolve any relative path against the project root."""
        p = Path(rel)
        return p if p.is_absolute() else (self._root / p)

    def relativize(self, path: str | os.PathLike) -> str:
        """Express a path relative to the project root, for portable storage.

        Paths outside the root are returned unchanged (absolute), so nothing is
        silently rewritten into a location that does not exist.
        """
        p = Path(path)
        try:
            return str(p.resolve().relative_to(self._root))
        except ValueError:
            return str(p)

    def path(self, key: str) -> Path:
        """Resolve a path defined under the `paths:` section against the root."""
        rel = self._data["paths"][key] if "paths" in self._data else self._data[key]
        return self.resolve(rel)


def load_config(path: str | os.PathLike | None = None) -> Config:
    """Load configuration. Defaults to <root>/config/config.yaml."""
    root = project_root()
    load_dotenv(root)
    cfg_path = Path(path) if path else (root / "config" / "config.yaml")
    with open(cfg_path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return Config(data, root)
