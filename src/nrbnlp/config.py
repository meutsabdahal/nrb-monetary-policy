"""Load config/config.yaml, the single source of truth for paths and settings."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class Config:
    """Parsed config plus the project root that its relative paths refer to."""

    values: dict[str, Any]
    root: Path

    def path(self, relative: str) -> Path:
        """Resolve a path from the config against the project root."""
        return self.root / relative

    def digest(self) -> str:
        """Short SHA-256 of the parsed config, recorded in experiment logs.

        Hashing parsed values instead of file bytes means that editing comments or
        layout does not change the hash.
        """
        canonical = json.dumps(self.values, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def load_config(path: Path) -> Config:
    """Read a config file whose relative paths refer to the parent of its folder."""
    path = path.resolve()
    with path.open(encoding="utf-8") as handle:
        values = yaml.safe_load(handle)
    return Config(values=values, root=path.parent.parent)
